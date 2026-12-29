--[[
	TreadmillRun (ModuleScript em StarterPlayer > StarterPlayerScripts): correr na própria esteira.
	Quem mexe o personagem de um jogador é a tela dele, então é aqui que a esteira o segura no lugar:
	  • subiu na própria lona, já corre sozinho, sem segurar nada (TreadmillLook.Grip): o boneco vira para o painel, vai para o meio e fica
	    correndo parado. Quem empurra para a frente corre igual: a lona ganha, só nesta tela, a velocidade contrária à dele
	    (AssemblyLinearVelocity, a esteira rolante do Roblox). Para o lado ou para trás a lona solta e ele desce andando;
	  • pular (tecla, botão do celular ou controle) sai da esteira com um pulo para o lado livre; ela só pega de novo se ele voltar;
	  • num mini-jogo (TreadmillGames) o pulo e o lado são dele: a lona não solta e leva o corredor para a faixa que o jogo diz;
	  • avisa o servidor (remoto TreadmillRun): true na hora e a cada Refresh segundos, false quando para. Quem enche a barra e sobe o
	    nível é o servidor, que confere que ele está mesmo em cima da lona dele;
	  • a animação de correr do personagem (parado no mundo, o Roblox acha que ele está parado): toca a dele mesmo;
	  • a barra embaixo da tela enquanto ele está na esteira: a velocidade de agora em km/h, bem grande, e a do próximo nível; o nome da esteira, o
	    nível, quanto falta e qual é a próxima esteira a liberar;
	  • em volta de quem corre não tem texto nenhum (pedido do dono, 24/12): o ganho é a barra enchendo;
	  • a placa de melhorar a base ao lado da própria esteira (só o dono vê): a esteira troca quando a base sobe (Shared/LevelRules), então ela diz o
	    próximo nível, o que ele muda no treino (ou em que nível vem a próxima esteira), o preço e o botão, que faz a mesma compra do painel da base; com
	    dinheiro para comprar, um "!" pula em cima dela. Num mini-jogo ela desce no palco (os bueiros e o placar ficam naquele canto) e sobe de novo no fim;
	  • a festa de cada nível (Level): o letreiro "+2 km/h"; quando chega uma esteira nova, o nome dela, maior e com confete.
	  TreadmillRun.Start(screenGui)
	  TreadmillRun.Update(snapshot)   o State novo (o dinheiro e o nível da base: a placa)
	  TreadmillRun.Level(data)   o Event "TreadmillLevel" { level, speed, from, stage?, skin }
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local Format = require(Shared:WaitForChild("Format"))
local HudLayout = require(Shared:WaitForChild("HudLayout"))
local LevelBook = require(Shared:WaitForChild("LevelBook"))
local LevelRules = require(Shared:WaitForChild("LevelRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local PurchaseRules = require(Shared:WaitForChild("PurchaseRules"))
local SpeedLook = require(Shared:WaitForChild("SpeedLook"))
local TreadmillLook = require(Shared:WaitForChild("TreadmillLook"))
local TreadmillPlay = require(Shared:WaitForChild("TreadmillPlay"))
local TreadmillRules = require(Shared:WaitForChild("TreadmillRules"))
local BaseSign = require(script.Parent:WaitForChild("BaseSign"))
local FX = require(script.Parent:WaitForChild("FX"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local PanelKit = require(script.Parent:WaitForChild("PanelKit"))
local TreadmillFX = require(script.Parent:WaitForChild("TreadmillFX"))
local TreadmillGames = require(script.Parent:WaitForChild("TreadmillGames"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local TreadmillRun = {}

local C = UI.Colors
local S = Config.FX.Treadmill
local B = S.Bar
local MIDDLE = (Config.PlotLook.Treadmill.Belt.X0 + Config.PlotLook.Treadmill.Belt.X1) / 2 -- o meio da lona, no frame da esteira
local player = Players.LocalPlayer

type Card = { frame: Frame, title: TextLabel, level: TextLabel, speed: TextLabel, after: TextLabel, goal: TextLabel, fill: Frame, points: TextLabel }

local gui: ScreenGui? = nil
local card: Card? = nil
local remote: RemoteEvent? = nil
local belt: BasePart? = nil -- a lona da própria base
local model: Model? = nil
local running = false
local away = false -- pulou fora: a lona não pega de novo sozinha
local jumped = false -- pediu o pulo desde o quadro passado
local jumpAt = 0 -- a última vez que o botão de pular estava apertado
local hop: { side: Vector3, till: number }? = nil
local turned: Humanoid? = nil -- quem está com o AutoRotate desligado por nós
local runs, runSince = 0, 0 -- quantas vezes já correu nesta visita e desde quando corre agora
local toldAt = 0
local track: AnimationTrack? = nil
local trackOf: Animator? = nil
local snapshot: any = nil
local sign: any = nil -- a BaseSign da própria esteira, com o Model dela

local function nameOf(stage: number, used: any): string -- used = o modelo que entrou (o servidor diz); sem ele, os blocos: o nome de antes
	return Locale.T(TreadmillLook.NameKey(stage, nil, used or ""))
end

-- a própria base é a que tem o atributo Owner com o número dele
local function findBelt()
	local plots = workspace:FindFirstChild("Plots")
	local found: BasePart?, owner: Model? = nil, nil
	for _, plot in if plots then plots:GetChildren() else {} do
		if plot:GetAttribute("Owner") == player.UserId then
			local built = plot:FindFirstChild("Built")
			local m = built and built:FindFirstChild("Treadmill")
			local b = m and m:FindFirstChild("Belt")
			if m and m:IsA("Model") and b and b:IsA("BasePart") then
				found, owner = b, m
			end
		end
	end
	belt, model = found, owner
end

-- onde ele está na lona (no frame dela), ou nil fora dela. No pulo continua valendo
local function spot(b: BasePart, root: BasePart): Vector3?
	local at = b.CFrame:PointToObjectSpace(root.Position)
	local half = b.Size / 2
	if math.abs(at.X) <= half.X + 0.4 and math.abs(at.Z) <= half.Z + 0.4 and at.Y > half.Y and at.Y < half.Y + 9 then
		return at
	end
	return nil
end

-- com o pé na lona? (a raiz fica a HipHeight e meia raiz do chão; no R6, 2 studs de perna)
local function feetOn(b: BasePart, root: BasePart, humanoid: Humanoid, at: Vector3): boolean
	local legs = if humanoid.RigType == Enum.HumanoidRigType.R6 then 2 else humanoid.HipHeight
	return at.Y - b.Size.Y / 2 <= legs + root.Size.Y / 2 + S.Feet
end

-- a câmera manda no giro do boneco (trava de mira, primeira pessoa): aí ninguém mexe nele
local function cameraTurns(): boolean
	local ok, kind = pcall(function()
		return UserSettings():GetService("UserGameSettings").RotationType
	end)
	return ok and kind == Enum.RotationType.CameraRelative
end

local function letTurn()
	if turned then
		turned.AutoRotate = true
		turned = nil
	end
end

-- de frente para o painel, girando macio; o AutoRotate volta quando a lona solta
local function face(humanoid: Humanoid, root: BasePart, axis: Vector3, dt: number)
	if cameraTurns() then
		letTurn()
		return
	end
	if turned ~= humanoid then
		letTurn()
		humanoid.AutoRotate = false
		turned = humanoid
	end
	local ahead = Vector3.new(-axis.X, 0, -axis.Z).Unit
	local look = root.CFrame.LookVector
	local share = TreadmillLook.Turn(math.atan2(look:Cross(ahead).Magnitude, look:Dot(ahead)), dt)
	if share > 0 then
		root.CFrame = root.CFrame:Lerp(CFrame.lookAt(root.Position, root.Position + ahead), share)
	end
end

-- pular fora: cai ao lado da lona, do lado que o direcional pede ou do que estiver livre
local function hopOff(b: BasePart, root: BasePart, at: Vector3, move: Vector3)
	local toward = -b.CFrame.LookVector -- o +Z da lona
	local side = TreadmillLook.HopSide(at.Z, move:Dot(toward))
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { root.Parent :: Instance }
	params.RespectCanCollide = true
	local far = S.Hop.Speed * S.Hop.Time + 1
	if workspace:Raycast(root.Position, toward * side * far, params) and not workspace:Raycast(root.Position, toward * -side * far, params) then
		side = -side
	end
	hop = { side = toward * side * S.Hop.Speed, till = os.clock() + S.Hop.Time }
end

-- a animação de correr do próprio personagem (a do Animate), quando a do Roblox não toca sozinha
local function animate(character: Model, humanoid: Humanoid, on: boolean)
	local animator = humanoid:FindFirstChildOfClass("Animator")
	if not on or not animator then
		if track and track.IsPlaying then
			track:Stop(0.15)
		end
		return
	end
	local source = character:FindFirstChild("Animate")
	local folder = source and (source:FindFirstChild("run") or source:FindFirstChild("walk"))
	local animation = folder and folder:FindFirstChildOfClass("Animation")
	if not (animation and animation:IsA("Animation")) then
		return
	end
	if trackOf ~= animator then
		trackOf, track = animator, nil
	end
	local walk = source and source:FindFirstChild("walk")
	local walking = walk and walk:FindFirstChildOfClass("Animation")
	for _, other in animator:GetPlayingAnimationTracks() do
		local id = other.Animation and other.Animation.AnimationId
		if other ~= track and other.WeightTarget > 0.1 and (id == animation.AnimationId or (walking and walking:IsA("Animation") and id == walking.AnimationId)) then
			if track and track.IsPlaying then
				track:Stop(0.15) -- a do Roblox tocou: a nossa sai
			end
			return
		end
	end
	if not track then
		local made = animator:LoadAnimation(animation)
		made.Looped = true
		made.Priority = Enum.AnimationPriority.Movement
		track = made
	end
	local mine = track :: AnimationTrack
	if not mine.IsPlaying then
		mine:Play(0.15)
	end
	mine:AdjustSpeed(SpeedLook.Legs(TreadmillLook.Roll(humanoid.WalkSpeed))) -- as pernas andam com a lona
end

local function shown(speed: number): number -- o km/h da tela, com o nível da base
	return TreadmillRules.Shown(speed, tonumber(player:GetAttribute("BaseLevel")))
end

local function digits(n: number): string
	return Format.Digits(n, if Locale.Language() == "pt" then "." else ",")
end

local function tell(on: boolean)
	local now = os.clock()
	if remote and (on ~= running or (on and now - toldAt >= S.Refresh)) then
		toldAt = now
		remote:FireServer(on)
	end
	if on ~= running then
		if on then
			runs, runSince = runs + 1, now
		end
		player:SetAttribute("Treading", if on then true else nil) -- só nesta tela: a oferta do TREINO 2x espera uns minutos de esteira (StoreOffer)
	end
	running = on
end

local function dropSign()
	if sign then
		sign.Drop()
		sign = nil
	end
end

local function paintSign()
	local s = sign
	if not s then
		return
	end
	local tier = if type(snapshot) == "table" then TreadmillRules.TierOf(snapshot) else tonumber(s.Model:GetAttribute("Tier")) or 1
	local base = if type(snapshot) == "table" then LevelRules.Level(snapshot) else tonumber(player:GetAttribute("BaseLevel")) or 1
	local up, price = LevelRules.Next(base)
	local now = TreadmillLook.StepPoints(TreadmillRules.Rate(tier))
	local can = price ~= nil and type(snapshot) == "table" and PurchaseRules.Validate(snapshot, "Level", nil) == true
	local newer = LevelBook.Belts[tier + 1] -- o nível em que vem a próxima esteira
	s.Paint(
		if up then Locale.T("BASE_SIGN", { n = up }) elseif newer then Locale.T("BASE_SIGN_MAX") else Locale.T("TREAD_SIGN_MAX"),
		if up and newer and up >= newer then Locale.T("TREAD_SIGN_GAIN", { now = now, next = TreadmillLook.StepPoints(TreadmillRules.Rate(tier + 1)) })
			elseif up and newer and newer <= LevelBook.Open then Locale.T("TREAD_SIGN_AT", { n = newer })
			else Locale.T("TREAD_STEP", { n = now }),
		if price then PanelKit.Money(price) else nil,
		can
	)
	s.Alert.Enabled = can and not running and not s.Tucked -- correndo, nada escrito no ar em volta dele: o botão verde já chama
end

-- a placa ao lado da própria esteira; some e volta com a base
local function buildSign(m: Model, b: BasePart)
	dropSign()
	local P = S.Sign
	local L = Config.PlotLook.Treadmill.Belt
	local made: any = BaseSign.New({
		Name = "TreadmillSign", Size = P,
		Frame = b.CFrame * CFrame.new(-(L.X0 + L.X1) / 2, b.Size.Y / 2 - L.Top, 0) * CFrame.new(P.X, 0, P.Z) * CFrame.Angles(0, math.rad(P.Turn + 180), 0),
		Buy = function(button: TextButton)
			PanelKit.Buy(button, "Level", nil, snapshot)
			paintSign() -- o State novo chega antes da resposta da compra: sem isto ficava o preço antigo no botão
		end,
	})
	made.Model = m
	sign = made
	paintSign()
end

-- num mini-jogo a placa desce no palco, inteira, e no fim sobe de novo; a lona dela só responde em cima
local function tuckSign(down: boolean)
	local s = sign
	if not s or (s.Tucked == true) == down then
		return
	end
	s.Tucked, s.Homes = down, s.Homes or {}
	for _, piece in s.Folder:GetChildren() do
		if piece:IsA("BasePart") then
			local home = s.Homes[piece] or piece.CFrame
			s.Homes[piece] = home
			local goal = if down then home - Vector3.new(0, S.Sign.Sink, 0) else home
			if UI.lessMotion() then
				piece.CFrame = goal
			else
				TweenService:Create(piece, TweenInfo.new(0.4, Enum.EasingStyle.Back, if down then Enum.EasingDirection.In else Enum.EasingDirection.Out), { CFrame = goal }):Play()
			end
		end
	end
	s.Button.Active = not down
	paintSign()
end

function TreadmillRun.Update(data: any)
	snapshot = data
	paintSign()
end

-- a barra fica no lugar das armas: enquanto ela está ali, elas saem
local function place()
	local at = HudLayout.Of(Hud.Screen(Vector2.new(B.W, B.H))).Dock
	card.frame.Position = UDim2.fromOffset(at.X + at.W / 2, at.Y + at.H)
end

local function show(standing: boolean)
	local c, m = card, model
	if not c then
		return
	end
	local on = standing and m ~= nil
	if on ~= c.frame.Visible then
		c.frame.Visible = on
		player:SetAttribute("HandsBusy", if on then true else nil)
		Hud.Dock("Treadmill", if on then Vector2.new(B.W, B.H) else nil)
		place()
	end
	if not (standing and m) then
		return
	end
	local level = math.floor(tonumber(m:GetAttribute("Level")) or 0)
	local skin = m:GetAttribute("Skin")
	local tone = TreadmillLook.Tones(TreadmillLook.Stage(level), nil, skin or "").Color
	local rgb = Color3.fromRGB(tone[1], tone[2], tone[3])
	c.title.Text = UI.upper(nameOf(TreadmillLook.Stage(level), skin))
	c.title.TextColor3 = rgb
	c.level.Text = tostring(level)
	c.speed.Text = Locale.T("TREADMILL_SPEED", { speed = digits(shown(TreadmillRules.Speed(level))) })
	c.after.Text = if TreadmillRules.Need(level) == nil then "" else Locale.T("TREAD_AFTER", { next = digits(shown(TreadmillRules.Speed(level + 1))) }) -- no máximo, quem diz é o Goal
	local long = #c.speed.Text > 9 -- num nível alto da base o número tem mais algarismos: ele fica com o lugar do próximo
	c.speed.Size, c.after.Visible = UDim2.fromOffset(if long then 166 else 104, 24), not long
	local stage, at = TreadmillLook.Next(level)
	local need = TreadmillRules.Need(level)
	c.points.Text = if need then Format.Short(TreadmillLook.Points(tonumber(m:GetAttribute("Bar")) or 0)) .. " / " .. Format.Short(TreadmillLook.Points(need)) else ""
	c.goal.Text = if not running
		then Locale.T("TREAD_HINT")
		elseif runs <= S.LeaveTip.Times and os.clock() - runSince < S.LeaveTip.Time then Locale.T("TREAD_LEAVE")
		elseif stage then Locale.T("TREAD_GOAL", { name = nameOf(stage, m:GetAttribute("NextSkin")), level = at })
		else Locale.T("TREAD_MAX")
	c.goal.Text = UI.upper(c.goal.Text)
	c.goal.TextColor3 = if running then C.White else C.Action
	local progress = TreadmillRules.Progress(level, tonumber(m:GetAttribute("Bar")) or 0)
	-- a geleia usa a cor da esteira bem viva (as velhas são desbotadas)
	local hue, strong = rgb:ToHSV()
	c.fill(progress, if strong < 0.2 then C.Action else Color3.fromHSV(hue, math.max(strong, 0.86), 1), if progress >= c.last then 0.25 else nil) -- nível novo: volta do começo, sem andar para trás
	c.last = progress
end

local function build(screen: ScreenGui)
	local frame = UI.create("Frame", {
		Name = "TreadmillBar", AnchorPoint = Vector2.new(0.5, 1), Size = UDim2.fromOffset(B.W, B.H),
		BackgroundTransparency = 1, Visible = false, Parent = screen,
	})
	UI.autoScale(frame)
	local function text(name: string, x: number, y: number, w: number, h: number, props: { [string]: any }): TextLabel
		props.Name, props.Position, props.Size, props.Parent, props.Text, props.Font, props.ZIndex = name, UDim2.fromOffset(x, y), UDim2.fromOffset(w, h), props.Parent or frame, props.Text or "", UI.TitleFont, 8
		return UI.label(props)
	end
	local x = B.Medal + 2 -- tudo que não é a medalha
	local title = text("Title", x, 0, B.W - x - 14, 28, { TextXAlignment = Enum.TextXAlignment.Left, StrokeThickness = 4 })
	local rail, fill, arrows = Toy.Bar(frame, { Name = "Rail", Position = UDim2.fromOffset(B.Medal / 2, 28), Size = UDim2.fromOffset(B.W - B.Medal / 2, B.Tube) }, C.Action, Color3.fromHex("#2F8DFF"), true)
	local points = UI.label({ Name = "Points", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.54, 0.5), Size = UDim2.new(1, -110, 0, 30), Text = "", Font = UI.TitleFont, StrokeThickness = 3.5, ZIndex = 6, Parent = rail })
	-- a medalha com o nível, na ponta do tubo
	local medal = Toy.Image(frame, "Medal", "toy_medalha", { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromOffset(B.Medal / 2, 28 + B.Tube / 2), Size = UDim2.fromOffset(B.Medal, B.Medal), ZIndex = 7 })
	local level = text("Level", 16, 24, B.Medal - 32, 40, { StrokeThickness = 4, Parent = medal })
	-- embaixo do tubo: o tênis, a velocidade de agora e a do próximo nível; do outro lado, a esteira que vem depois
	local foot = 28 + B.Tube + 2
	UI.icon({ Name = "Icon", Position = UDim2.fromOffset(x, foot - 1), Size = UDim2.fromOffset(28, 28), ZIndex = 8, Parent = frame }, AssetIds.tenis or AssetIds.esteira, "")
	local speed = text("Speed", x + 32, foot, 104, 24, { StrokeThickness = 3, TextColor3 = Color3.fromHex("#5FE1FF"), TextXAlignment = Enum.TextXAlignment.Left })
	local after = text("After", x + 138, foot, 62, 24, { TextColor3 = C.Gain, StrokeThickness = 3, TextXAlignment = Enum.TextXAlignment.Left })
	local goal = text("Goal", x + 204, foot + 1, B.W - x - 216, 22, { StrokeThickness = 3, TextXAlignment = Enum.TextXAlignment.Right })
	card = { frame = frame, title = title, level = level, medal = medal, speed = speed, after = after, goal = goal, fill = fill, arrows = arrows, points = points, last = 0 }
	place()
	screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(place)
end

function TreadmillRun.Level(data: any)
	local level = math.floor(tonumber(data.level) or 0)
	local now, before = shown(tonumber(data.speed) or TreadmillRules.Speed(level)), shown(tonumber(data.from) or TreadmillRules.Speed(level - 1))
	local stage = tonumber(data.stage)
	FX.Sound(if stage then "Legendary" else "LevelUp", nil, 0.5) -- só o dono recebe o Event: sem posição. Baixo: é o único som dela
	local screen = gui
	if not screen then
		return
	end
	local old = screen:FindFirstChild("TreadmillUp")
	if old then
		old:Destroy()
	end
	local time = if stage then S.NewTime else S.UpTime
	local size = if stage then 92 else 84
	local holder, fade = UI.burst(screen, "TreadmillUp", if stage then nameOf(stage, data.skin) .. "!" else Locale.T("TREAD_UP", { n = digits(now - before) }), size, 0.24)
	local star = holder:FindFirstChild("Burst")
	if stage and star and star:IsA("ImageLabel") then -- o nome da esteira é comprido: o estouro abre para os lados
		star.ScaleType, star.Size = Enum.ScaleType.Stretch, UDim2.fromOffset(size * 8.4, size * 3.3)
	end
	UI.label({
		Name = "Speed", AnchorPoint = Vector2.new(0.5, 0), Position = UDim2.new(0.5, 0, 1, math.floor(size * 0.7)), Size = UDim2.new(1, 0, 0, 44), Font = UI.TitleFont, TextColor3 = C.Gain, StrokeThickness = 4,
		Text = if stage then Locale.T("TREAD_NEW_SUB", { now = digits(now) }) else Locale.T("TREAD_UP_SUB", { level = level, now = digits(now) }),
		Parent = holder,
	})
	if stage then
		local row = TreadmillLook.Tones(stage, nil, data.skin or "")
		Juice.Confetti(screen, 80, { Color3.fromRGB(row.Color[1], row.Color[2], row.Color[3]), Color3.fromRGB(row.Belt[1], row.Belt[2], row.Belt[3]), C.White })
	end
	task.delay(time, function()
		if holder.Parent then
			fade(0.25)
			local label = holder:FindFirstChild("Speed")
			if label then
				label:Destroy()
			end
			task.wait(0.3)
			holder:Destroy()
		end
	end)
end

local function step(dt: number)
	local b, m = belt, model
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	-- o pulo vem do JumpRequest e, por garantia, do próprio Humanoid (todo controle escreve nele); segurar conta uma vez
	local pressing = jumped or (humanoid ~= nil and humanoid.Jump)
	local jump = pressing and os.clock() - jumpAt > 0.12
	jumped = false
	if pressing then
		jumpAt = os.clock()
	end
	if not (b and m and b.Parent and character and humanoid and root and root:IsA("BasePart")) then
		if running then
			tell(false)
		end
		away, hop = false, nil
		letTurn()
		return
	end
	local at = if humanoid.Health > 0 then spot(b, root) else nil
	local move = humanoid.MoveDirection
	local axis, side = b.CFrame.RightVector, b.CFrame.LookVector
	local playing, toX, toZ = TreadmillGames.Hold(m)
	local wish = if playing and toX then "Rest" else TreadmillLook.Wish(move.Magnitude, -move:Dot(axis))
	local on, left = TreadmillLook.Grip(running, away, at ~= nil, at ~= nil and feetOn(b, root, humanoid, at), wish, jump and not playing)
	if left and not away and at then
		hopOff(b, root, at, move)
	end
	away = left
	local push = Vector3.zero
	if on and at then
		push = -move * humanoid.WalkSpeed
		if toX and toZ then
			push += axis * TreadmillPlay.Pull(at.X + MIDDLE - toX) - side * TreadmillPlay.Pull(at.Z - toZ)
		else
			push += axis * TreadmillLook.Center(at.X) - side * TreadmillLook.Center(at.Z)
		end
		push = Vector3.new(push.X, 0, push.Z)
		face(humanoid, root, axis, dt)
	else
		letTurn()
	end
	if (b.AssemblyLinearVelocity - push).Magnitude > 1e-3 then
		b.AssemblyLinearVelocity = push
	end
	local leap = hop
	if leap then
		if on or os.clock() >= leap.till then
			hop = nil
		else -- no ar o Humanoid freia quem não anda: a velocidade para o lado é dada a cada quadro
			root.AssemblyLinearVelocity = Vector3.new(leap.side.X, root.AssemblyLinearVelocity.Y, leap.side.Z)
		end
	end
	if on ~= running then
		TreadmillFX.Rolling(m, if on then humanoid.WalkSpeed else nil)
	elseif on then
		TreadmillFX.Rolling(m, humanoid.WalkSpeed)
	end
	-- as setas de dentro da barra correm junto com a lona
	local arrows = card and card.arrows
	if on and arrows and not UI.lessMotion() then
		local tile = arrows.TileSize.X.Offset
		arrows.Position = UDim2.fromOffset(-tile + (os.clock() * TreadmillLook.Roll(humanoid.WalkSpeed) * B.Belt) % tile, 0)
	end
	local changed = on ~= running
	tell(on)
	if changed then
		paintSign()
	end
	animate(character, humanoid, on)
end

function TreadmillRun.Start(screen: ScreenGui)
	gui = screen
	build(screen)
	remote = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("TreadmillRun", 20) :: any
	UserInputService.JumpRequest:Connect(function()
		jumped = true
	end)
	RunService.PreSimulation:Connect(function(dt: number)
		local ok, err = pcall(step, dt)
		if not ok then
			warn("[TreadmillRun]", err)
			belt = nil -- procura de novo na próxima volta, sem repetir o erro a cada quadro
		end
	end)
	while true do
		findBelt()
		if belt and model and (not sign or sign.Model ~= model or not sign.Folder.Parent) then
			local ok, err = pcall(buildSign, model, belt)
			if not ok then
				warn("[TreadmillRun] placa:", err)
				dropSign()
			end
		elseif not belt then
			dropSign()
		end
		tuckSign(model ~= nil and TreadmillGames.Busy(model))
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		show(belt ~= nil and root ~= nil and root:IsA("BasePart") and spot(belt, root) ~= nil)
		task.wait(0.2)
	end
end

return TreadmillRun
