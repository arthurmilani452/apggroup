--[[
	Natal (ModuleScript em StarterPlayer > StarterPlayerScripts): o Natal na tela de cada jogador. Quem liga o evento, monta a praça e
	dá o presente é o servidor (Game/Natal); aqui só se mostra. Sem o atributo Natal do Workspace nada disto liga.
	  • Natal.Start({ Host, Order })  o ClientMain chama, num pcall: Host = a coluna dos avisos, Order() = a ordem do próximo aviso
	  • Natal.SetSnapshot(snapshot)   recebe o State: Natal = { Count, Ready, NextAt }
	  • Natal.Gift(data)              o Event "NatalGift" { number, items = { { kind, amount, id? } }, next? }: abre o cartão do presente.
	                                  Espera a vez: nunca por cima do título, do tutorial, de um roubo, de uma fuga ou de outro painel
	  • Natal.Notice(host, ordem)     o aviso "tem um presente para você na praça" (uma vez por entrada; some sozinho ou no toque)
	O que aparece:
	  - as lâmpadas (peças Luz1_, Luz2_ e Luz3_ da árvore e dos varais) acendem em roda; com menos movimento ficam acesas, paradas;
	  - a placa em cima do Ladrão Noel: PRESENTE DO DIA com o presente balançando, ou VOLTE AMANHÃ e o tempo que falta;
	  - a caixinha de música na árvore, que some a NatalScreenRules.MusicRange studs e obedece ao botão "Som de fundo" (AmbienceOff).
	Como fica leve: as lâmpadas são achadas quando chegam (DescendantAdded da pasta Map.Natal e do Map.PlazaDecor), nunca varrendo o
	mapa; um laço só, a cada NEAR s com a câmera perto da árvore e a cada FAR s longe, onde ele só mede a distância; a cor de uma
	lâmpada só muda quando o grupo dela acende ou apaga. Imagem ou som ainda sem ID no AssetIds: o presente é desenhado com peças da
	interface, e o som fica mudo.
]]

local ContextActionService = game:GetService("ContextActionService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local Config = require(Shared:WaitForChild("Config")) :: any
local Locale = require(Shared:WaitForChild("Locale"))
local Rules = require(Shared:WaitForChild("NatalScreenRules"))
local Alarm = require(script.Parent:WaitForChild("Alarm"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local Natal = {}

local C = UI.Colors
local player = Players.LocalPlayer

-- o cartão, em pixels da tela de referência (1280 x 720): cabe no celular deitado e em pé
local K = {
	W = 640, H = 590,
	Button = { W = 280, H = 66 },
	Tomorrow = 54, -- a linha do presente de amanhã: altura, tamanho da letra e dos ícones
	Words = 32, Small = 44,
	Gap = 14,
	Tile = { W = 186, H = 268, Gap = 14, Icon = 124, Top = 14 },
	Box = 216, -- a caixa fechada
	Shakes = 9, ShakeTime = 0.1, -- as tremidas da caixa antes de abrir (cada uma mais forte)
	Burst = 0.35, -- o estouro cresce e some
	Step = 0.16, -- um prêmio depois do outro
	Count = 0.5, -- o dinheiro contando
	Confetti = 60,
	Bulbs = 11, -- as lampadinhas embaixo do título
}
-- a placa: tamanho em studs mais pixels (de longe ainda dá para ver o presente balançando)
local SIGN = { Studs = { 6, 3.6 }, Px = { 84, 50 }, Up = 6.4, Front = 3.5, Max = 150, Swing = 12, SwingTime = 0.7 }
local DEEP_GREEN, DEEP_ORANGE = Color3.fromHex("#1FA544"), Color3.fromHex("#D96A00") -- em cima do papel branco
local NOTICE = { W = 440, H = 88, Pad = 10, Life = 7 }
local TREE = Vector3.new(0, 14, 0) -- o meio da árvore, no centro da praça
local GIVER = { 0, 1.3, 8.2 } -- o pé do Ladrão Noel, se o Config.Natal não disser
local MUSIC = { Volume = 0.3, From = 12, Out = 6 } -- volume da caixinha; inteiro até From studs; Out = quanto além do alcance ela para
local NEAR, FAR = 0.2, 1 -- s entre as voltas do laço
local WAIT = 0.25 -- s entre as espiadas de quem espera a vez
local HOLD = 20 -- s: nenhum prompt segura mais que isto (o que some da mão sem avisar não prende o cartão)
local DIM = 0.7 -- a lâmpada apagada: quanto da cor dela vai para o escuro
local RED, GREEN, WHITE = C.Danger, UI.deep(C.Buy), C.White
local BULB = { C.Danger, C.Action, C.Gain, C.Blue }

local started, running = false, false
local natal: any = nil -- o Natal do último State
local called = false
local heldAt: number? = nil -- quando o jogador começou a segurar o botão de um prompt
local serial = 0
local folder: Folder? = nil
local links: { RBXScriptConnection } = {}

local function on(): boolean
	return Workspace:GetAttribute("Natal") == true
end

local function over(): number?
	local spec = Config.Natal
	return if type(spec) == "table" and spec.Test ~= true and type(spec.Until) == "number" then spec.Until else nil
end

local function keep(conn: RBXScriptConnection)
	table.insert(links, conn)
end

---------------------------------------------------------------------
-- A caixa de presente: o ícone, ou (sem o ID) desenhada com peças da interface
---------------------------------------------------------------------
local function piece(parent: Instance, x: number, y: number, w: number, h: number, color: Color3, round: number, line: number, rotation: number?)
	return UI.create("Frame", {
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(x, y), Size = UDim2.fromScale(w, h),
		BackgroundColor3 = color, BorderSizePixel = 0, Rotation = rotation or 0, Skin = false, Parent = parent,
	}, { UI.create("UICorner", { CornerRadius = UDim.new(round, 0) }), UI.border(C.Ink, line) })
end

-- line = a grossura do contorno da caixa desenhada
local function giftArt(props: { [string]: any }, line: number): GuiObject
	props.Name = props.Name or "Gift"
	props.BackgroundTransparency = 1
	if AssetIds.presente then
		props.Image = AssetIds.presente
		props.ScaleType = Enum.ScaleType.Fit
		return UI.create("ImageLabel", props)
	end
	local art = UI.create("Frame", props)
	piece(art, 0.33, 0.16, 0.3, 0.2, C.Action, 0.5, line, 24)
	piece(art, 0.67, 0.16, 0.3, 0.2, C.Action, 0.5, line, -24)
	piece(art, 0.5, 0.65, 0.78, 0.58, RED, 0.1, line)
	piece(art, 0.5, 0.65, 0.17, 0.58, C.Action, 0, line)
	piece(art, 0.5, 0.35, 0.92, 0.2, RED:Lerp(WHITE, 0.18), 0.25, line)
	piece(art, 0.5, 0.35, 0.19, 0.2, C.Action, 0, line)
	piece(art, 0.5, 0.2, 0.17, 0.17, C.Action:Lerp(WHITE, 0.3), 0.5, line)
	return art
end

---------------------------------------------------------------------
-- As lâmpadas
---------------------------------------------------------------------
local lamps: { [BasePart]: number } = {}
local colors: { [BasePart]: Color3 } = {} -- a cor acesa de cada uma
local lit = 0

local function glow(part: BasePart, bright: boolean)
	local color = colors[part]
	part.Color = if bright then color else color:Lerp(Color3.new(), DIM)
end

local function addLamp(d: Instance)
	if not d:IsA("BasePart") then
		return
	end
	local group = Rules.Group(d.Name)
	if group then
		if not lamps[d] then
			lamps[d], colors[d] = group, d.Color
		end
		glow(d, Rules.Bright(lit, group))
	end
end

-- a lâmpada que sai leva a cor dela de volta: se a mesma peça voltar, não entra apagada
local function dropLamp(d: any)
	if lamps[d] then
		glow(d, true)
		lamps[d], colors[d] = nil, nil
	end
end

local function light(want: number)
	if want == lit then
		return
	end
	for part, group in lamps do
		local bright = Rules.Bright(want, group)
		if bright ~= Rules.Bright(lit, group) then
			glow(part, bright)
		end
	end
	lit = want
end

---------------------------------------------------------------------
-- A placa do Ladrão Noel e a caixinha de música
---------------------------------------------------------------------
type Sign = { Point: Part, Gui: BillboardGui, Art: GuiObject, Plate: Frame, Title: TextLabel, Left: TextLabel, Swing: Tween, Kind: string?, Swings: boolean }
local sign: Sign? = nil
local music: Sound? = nil
local musicTween: Tween? = nil
local musicOn = false

local function ghost(name: string, at: Vector3): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = Vector3.one
	part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.CastShadow = true, false, false, false, false
	part.Transparency = 1
	part.CFrame = CFrame.new(at)
	part.Parent = folder
	return part
end

-- o pé do Ladrão Noel: a âncora que o servidor pôs em Map.Natal, ou o lugar do Config
local function giverAt(): Vector3
	local map = Workspace:FindFirstChild("Map")
	local scene = map and map:FindFirstChild("Natal")
	for _, m in if scene then scene:GetChildren() else {} do
		local anchor = m:GetAttribute("Model3D") == "LadraoNoel" and m:FindFirstChild("Anchor")
		if anchor and anchor:IsA("BasePart") then
			return anchor.Position
		end
	end
	local spec = Config.Natal
	local at = if type(spec) == "table" and type(spec.GiverAt) == "table" then spec.GiverAt else GIVER
	return Vector3.new(at[1], at[2], at[3])
end

local function text(props: { [string]: any }): TextLabel
	props.BackgroundTransparency = 1
	props.TextScaled = true
	props.Font = props.Font or UI.NumberFont
	props.TextColor3 = props.TextColor3 or WHITE
	return UI.create("TextLabel", props)
end

local function buildSign(): Sign
	local point = ghost("NatalSignPoint", giverAt() + Vector3.new(0, SIGN.Up, 0))
	local gui = UI.create("BillboardGui", {
		Name = "NatalSign", Adornee = point, Size = UDim2.new(SIGN.Studs[1], SIGN.Px[1], SIGN.Studs[2], SIGN.Px[2]), SizeOffset = Vector2.new(0, 0.5),
		StudsOffset = Vector3.new(0, 0, SIGN.Front), -- para o lado da câmera: os galhos da árvore passam por trás
		MaxDistance = SIGN.Max, AlwaysOnTop = false, LightInfluence = 0, ResetOnSpawn = false, Enabled = false,
	})
	local art = giftArt({
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.31), Size = UDim2.fromScale(0.56, 0.56), SizeConstraint = Enum.SizeConstraint.RelativeYY,
		Rotation = 0, ZIndex = 2, Parent = gui,
	}, 2)
	local plate = UI.create("Frame", {
		Name = "Plate", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.new(0.5, 0, 1, -4), Skin = false, Parent = gui,
	}, { UI.corner(12), UI.border(C.Ink, 4) })
	local title = text({ Name = "Title", Font = UI.TitleFont, Parent = plate })
	local left = text({ Name = "Left", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 0.92), Size = UDim2.fromScale(0.9, 0.4), TextColor3 = C.Ink, Parent = plate })
	gui.Parent = point
	local swing = TweenService:Create(art, TweenInfo.new(SIGN.SwingTime, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { Rotation = SIGN.Swing })
	return { Point = point, Gui = gui, Art = art, Plate = plate, Title = title, Left = left, Swing = swing, Kind = nil, Swings = false }
end

local function paintSign(s: Sign, kind: string?)
	s.Kind = kind
	s.Gui.Enabled = kind ~= nil
	local ready, waiting = kind == "ready", kind == "wait"
	s.Art.Visible = ready
	s.Left.Visible = waiting
	s.Plate.Size = UDim2.new(1, -8, if waiting then 0.62 else 0.4, 0)
	s.Plate.BackgroundColor3 = if ready then C.Action else C.Paper
	s.Title.TextColor3 = C.Ink
	s.Title.Position = UDim2.fromScale(0.05, if waiting then 0.08 else 0.12)
	s.Title.Size = UDim2.fromScale(0.9, if waiting then 0.42 else 0.76)
	s.Title.Text = Locale.T(if ready then "NATAL_READY" elseif waiting then "NATAL_WAIT" else "NATAL_LAST")
end

local function stepSign(distance: number)
	local s = sign
	if not s then
		return
	end
	local kind, left = Rules.Sign(natal, Workspace:GetServerTimeNow(), over())
	if kind ~= s.Kind then
		paintSign(s, kind)
	end
	if left then
		local words = Rules.Left(left)
		if s.Left.Text ~= words then
			s.Left.Text = words
		end
	end
	local swings = kind == "ready" and distance <= SIGN.Max and not UI.lessMotion()
	if swings ~= s.Swings then
		s.Swings = swings
		if swings then
			s.Art.Rotation = -SIGN.Swing
			s.Swing:Play()
		else
			s.Swing:Cancel()
			s.Art.Rotation = 0
		end
	end
end

-- o som da caixinha mora na árvore: o Roblox abaixa com a distância, e fora do alcance ela para de vez
local function stepMusic(distance: number)
	local want = distance <= Rules.MusicRange + MUSIC.Out and player:GetAttribute("AmbienceOff") ~= true
	if want == musicOn or (not want and not music) then
		return
	end
	local sound = music
	if not sound then
		local id = AssetIds.som_natal_caixinha
		if not id then
			return -- ainda sem o ID: silêncio
		end
		sound = UI.create("Sound", {
			Name = "NatalMusic", SoundId = id, Looped = true, Volume = 0, RollOffMode = Enum.RollOffMode.Linear,
			RollOffMinDistance = MUSIC.From, RollOffMaxDistance = Rules.MusicRange, Parent = ghost("NatalMusicPoint", TREE),
		})
		music = sound
	end
	musicOn = want
	if musicTween then
		musicTween:Cancel()
	end
	local s = sound :: Sound
	if want and not s.IsPlaying then
		s:Resume()
	end
	local tween = TweenService:Create(s, TweenInfo.new(Config.Ambience.Fade), { Volume = if want then MUSIC.Volume else 0 })
	musicTween = tween
	tween.Completed:Connect(function(state: Enum.PlaybackState)
		if state == Enum.PlaybackState.Completed and not want then
			s:Pause()
		end
	end)
	tween:Play()
end

---------------------------------------------------------------------
-- A vez: o cartão e o aviso não entram por cima de nada
---------------------------------------------------------------------
local function screens(): Instance
	return player:WaitForChild("PlayerGui")
end

local function busy(): { [string]: boolean }
	local gui = screens()
	local character = player.Character
	local function flag(name: string): any
		return character and character:GetAttribute(name)
	end
	local step = tonumber(player:GetAttribute("Tutorial"))
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return {
		Title = gui:FindFirstChild("AvenidaTitle") ~= nil,
		Cinema = gui:FindFirstChild("AvenidaCinema") ~= nil,
		Comic = gui:FindFirstChild("AvenidaComic") ~= nil,
		Museum = gui:FindFirstChild("AvenidaMuseum") ~= nil,
		Tutorial = step ~= nil and step <= Config.Tutorial.Steps,
		Chased = player:GetAttribute("Chased") == true,
		Knocked = flag("Knocked") == true,
		Alarm = Alarm.IsActive(),
		Carrying = (tonumber(flag("Carrying")) or 0) > 0,
		Hidden = flag("Hidden") == true,
		Holding = heldAt ~= nil and os.clock() - heldAt < HOLD,
		Dead = character == nil or (humanoid ~= nil and humanoid.Health <= 0),
	}
end

-- um painel do PanelKit na tela (o fundo escuro dele é o único botão solto ali)
local function panelOpen(): boolean
	local gui = screens():FindFirstChild("AvenidaPanels")
	return gui ~= nil and gui:FindFirstChildWhichIsA("TextButton") ~= nil
end

---------------------------------------------------------------------
-- O cartão do presente
---------------------------------------------------------------------
local function money(n: number): string
	return if n < 1e6 then "$" .. PanelKit.Full(n) else PanelKit.Money(n)
end

local function itemName(item: Rules.Item): string
	if item.Kind == "Decoder" then
		return Locale.T("SHOP_DECODER", { name = Locale.T("HUD_DEC_" .. tostring(item.Id)) })
	elseif item.Kind == "Parts" then
		return Locale.T("HUD_PARTS")
	elseif item.Kind == "Smoke" then
		return Locale.T("ESCAPE_Smoke")
	end
	return Locale.T("ESCAPE_Banana")
end

local function amountOf(item: Rules.Item): string
	return if item.Kind == "Money" then money(item.Amount) elseif item.Kind == "Parts" then "+" .. item.Amount else "x" .. item.Amount
end

-- uma linha só: "$3.000 + 10 Peças + Bomba de fumaça x2"
local function sentence(items: { Rules.Item }): string
	local words = {}
	for _, item in items do
		if item.Kind == "Money" then
			table.insert(words, money(item.Amount))
		elseif item.Kind == "Parts" then
			table.insert(words, item.Amount .. " " .. itemName(item))
		else
			table.insert(words, itemName(item) .. (if item.Amount > 1 then " x" .. item.Amount else ""))
		end
	end
	return table.concat(words, " + ")
end

local function playGift()
	local id = AssetIds.som_natal_presente
	if not id then
		return
	end
	local sound = Instance.new("Sound")
	sound.Name, sound.SoundId, sound.Volume, sound.Parent = "NatalGift", id, Config.Sounds.Volume, SoundService
	sound.Ended:Connect(function()
		sound:Destroy()
	end)
	task.delay(6, sound.Destroy, sound) -- o som que não carrega não fica para trás
	sound:Play()
end

local function tile(parent: Instance, item: Rules.Item, x: number, width: number): (Frame, () -> ())
	local T = K.Tile
	local card = UI.create("Frame", {
		Name = item.Kind, AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.new(0.5, x, 0.5, 0), Size = UDim2.fromOffset(width, T.H),
		ZIndex = 4, Parent = parent,
	})
	Toy.Plate(card, if item.Kind == "Money" then C.Buy else C.Action)
	UI.icon({
		Name = "Icon", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 0, T.Top), Size = UDim2.fromOffset(T.Icon, T.Icon), ZIndex = 5, Parent = card,
	}, AssetIds[item.Icon], "+")
	local cash = item.Kind == "Money"
	local amount = text({
		Name = "Amount", Position = UDim2.fromOffset(10, T.Top + T.Icon + (if cash then 26 else 4)), Size = UDim2.new(1, -20, 0, if cash then 60 else 46), Font = UI.TitleFont,
		TextColor3 = if cash then DEEP_GREEN else DEEP_ORANGE, ZIndex = 5, Parent = card,
	})
	UI.create("UITextSizeConstraint", { MaxTextSize = 50, Parent = amount })
	if cash then
		return card, function()
			UI.countTo(amount, 0, item.Amount, K.Count, function(n)
				amount.Text = "+" .. money(n)
			end)
		end
	end
	amount.Text = amountOf(item)
	local name = text({
		Name = "Item", Position = UDim2.fromOffset(8, T.Top + T.Icon + 52), Size = UDim2.new(1, -16, 0, 62), Text = itemName(item), TextColor3 = C.Ink, ZIndex = 5, Parent = card,
	})
	UI.create("UITextSizeConstraint", { MaxTextSize = 28, Parent = name })
	return card, function() end
end

-- o fio de lampadinhas na beira do topo, piscando como as da árvore
local function garland(header: Frame, alive: () -> boolean)
	UI.create("Frame", { Name = "Wire", AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromScale(0, 1), Size = UDim2.new(1, 0, 0, 4), BackgroundColor3 = C.Ink, BorderSizePixel = 0, ZIndex = 4, Parent = header })
	local bulbs = {}
	for i = 1, K.Bulbs do
		local color = BULB[(i - 1) % #BULB + 1]
		bulbs[i] = UI.create("Frame", {
			Name = "Bulb", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new((i - 0.5) / K.Bulbs, 0, 1, -3), Size = UDim2.fromOffset(17, 21), BackgroundColor3 = color,
			BorderSizePixel = 0, Skin = false, ZIndex = 4, Parent = header,
		}, { UI.create("UICorner", { CornerRadius = UDim.new(0.5, 0) }), UI.border(C.Ink, 3) })
	end
	if UI.lessMotion() then
		return
	end
	task.spawn(function()
		while alive() do
			local now = Rules.Lit(os.clock(), UI.lessMotion())
			for i, bulb in bulbs do
				local color = BULB[(i - 1) % #BULB + 1]
				bulb.BackgroundColor3 = if Rules.Bright(now, (i - 1) % 3 + 1) then color else color:Lerp(C.Night, 0.6)
			end
			task.wait(Rules.Step)
		end
	end)
end

-- o presente já é do jogador: se o cartão fechou antes de abrir a caixa (ou falhou), um aviso diz o que veio
local untold: string? = nil
local function tell()
	if untold then
		PanelKit.Toast(untold, "good")
		untold = nil
	end
end

-- "Amanhã:" e o que vem no próximo presente, com os mesmos ícones dos prêmios
local function nextRow(parent: Instance, items: { Rules.Item })
	local row = UI.create("Frame", { Name = "Row", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.fromScale(0.5, 0), BackgroundColor3 = C.Paper, ZIndex = 3, Parent = parent }, { UI.corner(14), UI.border(C.Ink, 3) })
	local x = 18
	local function word(name: string, words: string, color: Color3)
		local wide = TextService:GetTextSize(words, K.Words, UI.NumberFont, Vector2.new(1000, 100)).X + 2
		UI.create("TextLabel", {
			Name = name, Position = UDim2.fromOffset(x, 0), Size = UDim2.new(0, wide, 1, 0), BackgroundTransparency = 1, Text = words, Font = UI.NumberFont, TextSize = K.Words,
			TextColor3 = color, TextXAlignment = Enum.TextXAlignment.Left, ZIndex = 4, Parent = row,
		})
		x += wide
	end
	word("Text", (string.gsub(Locale.T("NATAL_TOMORROW", { what = "" }), "%s+$", "")), C.Ink)
	for _, item in items do
		UI.icon({ Name = item.Kind, AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.new(0, x + 14, 0.5, 0), Size = UDim2.fromOffset(K.Small, K.Small), ZIndex = 4, Parent = row }, AssetIds[item.Icon], "+")
		x += 14 + K.Small + 6
		word("Amount", amountOf(item), if item.Kind == "Money" then DEEP_GREEN else DEEP_ORANGE)
	end
	row.Size = UDim2.new(0, x + 18, 1, 0)
end

local function draw(data: any)
	local items, tomorrow = Rules.Items(data.items), Rules.Items(data.next)
	local open, action = true, "AvenidaNatalThanks"
	local shell = PanelKit.Shell({
		Name = "NatalGift", Width = K.W, Height = K.H, Title = Locale.T("NATAL_TITLE", { n = tonumber(data.number) or 1 }), HeaderColor = RED,
		OnClose = function()
			open = false
			ContextActionService:UnbindAction(action)
			tell()
		end,
	})
	local function alive(): boolean
		return open and shell.Panel.Parent ~= nil
	end
	garland(UI.create("Frame", { Name = "Rail", Position = UDim2.fromOffset(0, -14), Size = UDim2.new(1, 0, 0, 2), BackgroundTransparency = 1, ZIndex = 3, Parent = shell.Body }), alive)

	-- o palco: verde, com os raios e a retícula do kit
	local stage = UI.create("Frame", {
		Name = "Stage", Position = UDim2.fromOffset(0, 8), Size = UDim2.new(1, 0, 1, -(8 + K.Gap + K.Tomorrow + K.Gap + K.Button.H)), BackgroundColor3 = GREEN, ZIndex = 3, Parent = shell.Body,
	}, { UI.corner(16), UI.border(C.Ink, 5) })
	if AssetIds.kit_raios then
		UI.create("ImageLabel", {
			Name = "Rays", Position = UDim2.fromOffset(1, 1), Size = UDim2.new(1, -2, 1, -2), BackgroundTransparency = 1, Image = AssetIds.kit_raios, ImageTransparency = 0.78,
			ScaleType = Enum.ScaleType.Crop, ZIndex = 0, Parent = stage,
		}, { UI.corner(16) })
	end
	local box = giftArt({ AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromOffset(K.Box, K.Box), ZIndex = 4, Parent = stage }, 5)

	local function reveal()
		playGift()
		Juice.Confetti(shell.Panel.Parent.Parent, K.Confetti, { C.Danger, C.Action, C.Gain, WHITE })
		box:Destroy()
		local less = UI.lessMotion()
		if AssetIds.kit_estouro and not less then
			local burst = UI.create("ImageLabel", {
				Name = "Burst", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.4, 0.4), BackgroundTransparency = 1,
				Image = AssetIds.kit_estouro, ScaleType = Enum.ScaleType.Fit, ZIndex = 6, Parent = stage,
			})
			TweenService:Create(burst, TweenInfo.new(K.Burst, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Size = UDim2.fromScale(1.3, 1.3) }):Play()
			TweenService:Create(burst, TweenInfo.new(K.Burst * 0.6, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, K.Burst * 0.7), { ImageTransparency = 1 }):Play()
			task.delay(K.Burst * 1.4, burst.Destroy, burst)
		end
		-- os prêmios, um depois do outro
		local wide = math.min(K.Tile.W, (K.W - 100 - (#items - 1) * K.Tile.Gap) / math.max(1, #items))
		for i, item in items do
			local card, count = tile(stage, item, (i - (#items + 1) / 2) * (wide + K.Tile.Gap), wide)
			if less then
				count()
			else
				card.Visible = false
				task.delay(K.Burst * 0.6 + (i - 1) * K.Step, function()
					if alive() then
						card.Visible = true
						UI.popIn(card)
						count()
						UISound.Play("UiTab")
					end
				end)
			end
		end
		-- o presente de amanhã, ou a despedida no último dia
		local strip = UI.create("Frame", {
			Name = "Tomorrow", AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 0, 1, -(K.Button.H + K.Gap)), Size = UDim2.new(1, 0, 0, K.Tomorrow), BackgroundTransparency = 1, ZIndex = 3, Parent = shell.Body,
		})
		if data.next == nil then
			local bye = text({ Name = "Last", Size = UDim2.fromScale(1, 1), Text = Locale.T("NATAL_LAST"), Font = UI.TitleFont, TextColor3 = C.Action, ZIndex = 4, Parent = strip })
			UI.create("UITextSizeConstraint", { MaxTextSize = 44, Parent = bye })
		elseif #tomorrow > 0 then
			nextRow(strip, tomorrow)
		end
		local thanks = UI.button({
			Name = "Primary", AnchorPoint = Vector2.new(0.5, 1), Position = UDim2.fromScale(0.5, 1), Size = UDim2.fromOffset(K.Button.W, K.Button.H), BackgroundColor3 = C.Action, ZIndex = 4, Parent = shell.Body,
		}, Locale.T("NATAL_THANKS"), shell.Close)
		if not less then
			UI.popIn(thanks)
		end
		ContextActionService:BindActionAtPriority(action, function(_, state)
			if state == Enum.UserInputState.Begin then
				shell.Close()
			end
			return Enum.ContextActionResult.Sink
		end, false, Enum.ContextActionPriority.High.Value, Enum.KeyCode.Return, Enum.KeyCode.KeypadEnter)
		if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad or GuiService:IsTenFootInterface() then
			GuiService.SelectedObject = thanks
		end
		untold = nil
	end

	if UI.lessMotion() then
		reveal()
		return
	end
	-- a caixa treme, cada vez mais, incha e abre
	task.spawn(function()
		for i = 1, K.Shakes do
			TweenService:Create(box, TweenInfo.new(K.ShakeTime, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), {
				Rotation = (if i % 2 == 0 then 1 else -1) * (2 + i), Size = UDim2.fromOffset(K.Box * (1 + 0.02 * i), K.Box * (1 + 0.02 * i)),
			}):Play()
			task.wait(K.ShakeTime)
			if not alive() then
				return
			end
		end
		local ok, err = pcall(reveal)
		if not ok then
			warn("[Natal] a caixa não abriu:", err)
			shell.Close()
		end
	end)
end

function Natal.Gift(data: any)
	if type(data) ~= "table" or type(data.items) ~= "table" then
		return
	end
	serial += 1
	local ticket = serial
	while ticket == serial and (not Rules.Free(busy()) or panelOpen()) do
		task.wait(WAIT)
	end
	if ticket ~= serial then
		return -- chegou outro presente enquanto este esperava
	end
	local words = sentence(Rules.Items(data.items))
	untold = if words ~= "" then words else nil
	local ok, err = pcall(draw, data)
	if not ok then
		warn("[Natal] o cartão do presente falhou:", err)
		pcall(PanelKit.CloseCurrent)
		tell()
	end
end

---------------------------------------------------------------------
-- O aviso de que o presente do dia está esperando
---------------------------------------------------------------------
function Natal.Notice(host: GuiObject, order: number): TextButton
	local N = NOTICE
	local card = UI.create("TextButton", {
		Name = "NatalCall", LayoutOrder = order, Text = "", AutoButtonColor = false, Selectable = false, -- no controle, não rouba a seleção de quem está jogando
		Skin = false, Size = UDim2.fromOffset(N.W, N.H), Parent = host,
	})
	Toy.Plate(card, RED, 0.62)
	local size = N.H - 2 * N.Pad
	local face = { Position = UDim2.fromOffset(N.Pad + 2, N.Pad), Size = UDim2.fromOffset(size, size), Parent = card }
	if AssetIds.noel then
		UI.icon(face, AssetIds.noel, "").Name = "Gift"
	else
		giftArt(face, 2)
	end
	local label = text({
		Name = "Text", Position = UDim2.fromOffset(size + 2 * N.Pad + 6, N.Pad), Size = UDim2.new(1, -(size + 3 * N.Pad + 10), 1, -2 * N.Pad), Text = Locale.T("NATAL_CALL"),
		TextXAlignment = Enum.TextXAlignment.Left, TextColor3 = C.Ink, ZIndex = 2, Parent = card,
	})
	UI.create("UITextSizeConstraint", { MaxTextSize = 27, Parent = label })
	UI.popIn(card)
	UISound.Play("UiOpen")
	local gone = false
	local function close()
		if not gone then
			gone = true
			UI.popOut(card, Config.UI.Motion.CloseTime)
		end
	end
	card.Activated:Connect(close)
	task.delay(N.Life, close)
	return card
end

---------------------------------------------------------------------
-- O laço
---------------------------------------------------------------------
function Natal.SetSnapshot(snapshot: any)
	natal = if type(snapshot) == "table" and type(snapshot.Natal) == "table" then snapshot.Natal else nil
end

local function distance(): number
	local camera = Workspace.CurrentCamera
	return if camera then (camera.CFrame.Position - TREE).Magnitude else math.huge
end

local function watch(root: Instance)
	keep(root.DescendantAdded:Connect(addLamp))
	keep(root.DescendantRemoving:Connect(dropLamp))
	for _, d in root:GetDescendants() do
		addLamp(d)
	end
end

local function seatSign()
	if sign then
		sign.Point.CFrame = CFrame.new(giverAt() + Vector3.new(0, SIGN.Up, 0))
	end
end

local function open(map: Instance)
	folder = UI.create("Folder", { Name = "NatalClient", Parent = Workspace })
	sign = buildSign()
	local function scene(child: Instance)
		if child.Name == "Natal" then
			keep(child.ChildAdded:Connect(function()
				task.defer(seatSign) -- a âncora chega antes dos filhos dela
			end))
			seatSign()
		elseif child.Name ~= "PlazaDecor" then
			return
		end
		watch(child)
	end
	keep(map.ChildAdded:Connect(scene))
	for _, child in map:GetChildren() do
		scene(child)
	end
	-- segurando o botão de um prompt (o assalto a um caixa, por exemplo), o cartão espera
	keep(ProximityPromptService.PromptButtonHoldBegan:Connect(function(_, who)
		heldAt = if who == player then os.clock() else heldAt
	end))
	local function release(_: ProximityPrompt, who: Player)
		heldAt = if who == player then nil else heldAt
	end
	keep(ProximityPromptService.PromptButtonHoldEnded:Connect(release))
	keep(ProximityPromptService.PromptTriggered:Connect(release))
end

local function close()
	for _, conn in links do
		conn:Disconnect()
	end
	table.clear(links)
	light(0)
	table.clear(lamps)
	table.clear(colors)
	if sign then
		sign.Swing:Cancel()
	end
	if folder then
		folder:Destroy()
	end
	folder, sign, music, musicTween, musicOn, heldAt = nil, nil, nil, nil, false, nil
end

local function step(host: GuiObject?, order: (() -> number)?): number
	local away = distance()
	local near = away <= Rules.LightRange
	light(if near then Rules.Lit(os.clock(), UI.lessMotion()) else 0)
	stepSign(away)
	stepMusic(away)
	if host and not called then
		local ready = Rules.Sign(natal, Workspace:GetServerTimeNow(), over()) == "ready"
		if ready and Rules.Call(called, Rules.Free(busy()), ready, panelOpen()) then
			called = true
			Natal.Notice(host, if order then order() else 0)
		end
	end
	return if near then NEAR else FAR
end

function Natal.Start(options: { Host: GuiObject?, Order: (() -> number)? }?)
	if started then
		return
	end
	started = true
	local opts = options or {}
	local function run()
		if running or not on() then
			return
		end
		running = true
		local map = Workspace:WaitForChild("Map", 30)
		if map then
			local built, err = pcall(open, map)
			local failing = not built
			if failing then
				warn("[Natal] não montou:", err)
			end
			while on() do
				local ok, result = pcall(step, opts.Host, opts.Order)
				if not ok and not failing then
					warn("[Natal]", result)
				end
				failing = not ok
				task.wait(if ok then result else FAR)
			end
			close()
		end
		running = false
	end
	Workspace:GetAttributeChangedSignal("Natal"):Connect(function()
		task.spawn(run)
	end)
	run()
end

return Natal
