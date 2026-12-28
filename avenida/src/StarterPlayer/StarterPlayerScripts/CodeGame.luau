--[[
	CodeGame (ModuleScript em StarterPlayer > StarterPlayerScripts): a SENHA DO DIA na tela deste jogador (Config.DailyCode). Segurou o botão do BARÃO
	TOUCINHO: a câmera chega na barriga dele, no 3D, e a pessoa monta o palpite com os desenhos. O servidor (Game/DailyCode) confere, guarda e paga;
	aqui só se manda o palpite e se mostra a resposta. A senha só chega depois do fim.
	  • CodeGame.Start(toast?)        liga o botão do porco e dá vida a ele (CodePig)
	  • CodeGame.SetSnapshot(state)   o State do servidor (snapshot.Code = o CodeRules.State)
	  • CodeGame.Open() -> boolean    abre a tela (o botão chama); CodeGame.Close()
	  • CodeGame.Key(n), Slot(i), Erase(), Try(), Skip()   os botões da tela (as conferências também usam)
	Teclado: 1 a 8, Backspace e Enter. Controle: o direcional e o A nas teclas, X apaga, Y tenta, B sai.
	Ninguém fica preso: o X, andar de verdade ou pular fecha na hora, e o que já foi tentado está guardado no servidor. A câmera é a de uma cena
	(Cutscenes.Film), então levar uma pancada ou nascer de novo também a devolve. Sem ela (outra cena na tela), o jogo continua igual, sem o zoom.
	Estão roubando a casa da pessoa: a tela sai da frente, para ela ver e ouvir o alarme (que espera qualquer cena acabar), sem cortar o prêmio dela.
	Errou: o porco ri, e as teclas já valem de novo. Abriu: ele espirra as moedas (com PULAR), e vem o cartão do dia.
]]

local ContextActionService = game:GetService("ContextActionService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local RobberyRules = require(Shared:WaitForChild("RobberyRules"))
local Rules = require(Shared:WaitForChild("CodeRules"))
local Alarm = require(script.Parent:WaitForChild("Alarm"))
local CodePig = require(script.Parent:WaitForChild("CodePig"))
local CodeScreen = require(script.Parent:WaitForChild("CodeScreen"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))
local Wayfinder = require(script.Parent:WaitForChild("Wayfinder"))

local CodeGame = {}

local D = Config.DailyCode
local S, V, M = D.Scene, D.View, D.UI
local ACTION = "AvenidaCodeKeys"
local K = Enum.KeyCode
local NUMBERS = { [K.One] = 1, [K.Two] = 2, [K.Three] = 3, [K.Four] = 4, [K.Five] = 5, [K.Six] = 6, [K.Seven] = 7, [K.Eight] = 8, [K.KeypadOne] = 1, [K.KeypadTwo] = 2, [K.KeypadThree] = 3, [K.KeypadFour] = 4, [K.KeypadFive] = 5, [K.KeypadSix] = 6, [K.KeypadSeven] = 7, [K.KeypadEight] = 8 }
local ERASE = { [K.Backspace] = true, [K.Delete] = true, [K.ButtonX] = true }
local TRY = { [K.Return] = true, [K.KeypadEnter] = true, [K.ButtonY] = true }
local KEEP = { AvenidaCode = true, AvenidaCinema = true, AvenidaAlarmEdge = true }
local RISE, TONE = 0.16, { [0] = -0.05, [1] = 0, [2] = 0.1 } -- cada janela soa mais aguda que a de antes, e a cor também se ouve (menos que um degrau)

type Open = {
	gui: ScreenGui, screen: any,
	day: number, slots: { [number]: number },
	busy: boolean, -- esperando o servidor, ou mostrando a resposta
	carded: number?, -- quando o cartão abriu (os.clock)
	scene: { At: number, Boom: boolean }?, -- a cena do fim (Boom = o espirro já saiu)
	boom: number?, -- o tranco da câmera
	still: boolean, walk: number?,
	hidden: { [Instance]: boolean }, look: number, -- quem está na frente da câmera
	back: { BasePart }, -- o que nasceria do chapéu dele
	later: any, -- o State que chegou no meio da resposta
	prompts: boolean, conns: { RBXScriptConnection }, ended: boolean,
}

local player = Players.LocalPlayer
local current: Open? = nil
local remote: RemoteFunction? = nil
local latest: Rules.State? = nil
local freshAt = 0
local say: ((string, string?) -> ())? = nil

-- o State de agora, com o relógio andando desde que ele chegou
local function now(): Rules.State?
	local state = latest
	if not state then
		return nil
	end
	local copy = table.clone(state)
	copy.Left = math.max(0, state.Left - math.floor(os.clock() - freshAt))
	return copy
end

local function keep(state: any)
	if type(state) == "table" then
		latest, freshAt = state, os.clock()
	end
end

---------------------------------------------------------------------
-- A câmera e quem está na frente dela
---------------------------------------------------------------------

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

local function shot(o: Open): (CFrame?, number?)
	local character = player.Character
	if o.ended or not character or character:GetAttribute("Knocked") == true then
		return nil
	end
	local size = UI.viewport()
	local aspect = size.X / math.max(size.Y, 1)
	local tall = aspect < 1
	local calm = UI.lessMotion()
	local u = if o.carded then (if calm then 1 else smooth((os.clock() - o.carded) / V.Turn)) else 0
	local eye, far, turn, tilt = Rules.Shot(aspect, if tall then V.Tall else V.Wide)
	if u > 0 then -- o cartão entra de um lado: o porco vai para o outro (em pé, ele sobe)
		local eye2, far2, turn2, tilt2 = Rules.Shot(aspect, if tall then V.TallCard else V.Card, if tall then nil else o.screen.Free())
		eye, far, turn, tilt = eye + (eye2 - eye) * u, far + (far2 - far) * u, turn + (turn2 - turn) * u, tilt + (tilt2 - tilt) * u
	end
	local x, y, push = 0, 0, 0
	if o.boom and not calm then -- o tranco do espirro: treme, e recua até aparecer a chuva de moedas (e o cartão a traz de volta)
		local t = os.clock() - o.boom
		local much = 0.22 * math.exp(-5.5 * t)
		x, y = much * math.sin(t * 47), much * math.cos(t * 39)
		push = smooth(t / V.Push.Time) * (1 - u) * math.clamp((V.Far - far) / V.Push.Back, 0, 1) -- (em pé ela já está longe)
	end
	local at = CFrame.new(x, eye + y + V.Push.Up * push, V.Front - far - V.Push.Back * push) * CFrame.Angles(0, math.pi - turn, 0) -- de frente para ele
		* CFrame.Angles(-tilt - math.rad(V.Push.Tilt) * push, 0, 0)
	return CodePig.Frame() * at, V.Lens
end

local function conceal(item: any, hide: boolean)
	if item:IsA("BillboardGui") then -- o nome em cima da cabeça
		item.Enabled = not hide
	else
		item.LocalTransparencyModifier = if hide then 1 else 0
	end
end

-- o poste do jardim fica bem atrás do porco e, visto de frente, nasceria do chapéu
local function behind(): { BasePart }
	local parts = {}
	local map = Workspace:FindFirstChild("Map")
	local decor = map and map:FindFirstChild("PlazaDecor")
	for _, item in if decor then decor:GetChildren() else {} do
		if item:IsA("Model") then
			local foot = item:FindFirstChild("Anchor")
			local at = CodePig.Frame():PointToObjectSpace(if foot and foot:IsA("BasePart") then foot.Position else item:GetPivot().Position)
			if math.abs(at.X) < V.Behind.Wide and at.Z > V.Behind.From and at.Z < V.Behind.To then
				for _, d in item:GetDescendants() do
					if d:IsA("BasePart") then
						table.insert(parts, d)
					end
				end
			end
		end
	end
	return parts
end

-- o boneco dela fica entre a câmera e o porco: some só nesta tela, como o de quem passar ali
local function veil(o: Open)
	if os.clock() - o.look > 0.3 then
		o.look = os.clock()
		local frame = CodePig.Frame()
		for part in o.hidden do
			o.hidden[part] = false
		end
		for _, part in o.back do
			o.hidden[part] = true
		end
		for _, other in Players:GetPlayers() do
			local character = other.Character
			local root = character and character:FindFirstChild("HumanoidRootPart")
			local at = if root and root:IsA("BasePart") then frame:PointToObjectSpace(root.Position) else nil
			if character and (other == player or (at and math.abs(at.X) < 6 and at.Z < 2 and at.Z > V.Front - V.Far)) then
				for _, d in character:GetDescendants() do
					if d:IsA("BasePart") or d:IsA("Decal") or (d:IsA("BillboardGui") and (d.Enabled or o.hidden[d] ~= nil)) then
						o.hidden[d] = true
					end
				end
			end
		end
	end
	-- com o cartão aberto, a moeda que caiu colada na câmera vira um prato gigante na frente dele
	local rain = o.carded and Workspace:FindFirstChild("AvenidaNoteRain")
	local eye = Workspace.CurrentCamera.CFrame.Position
	for _, coin in if rain then rain:GetChildren() else {} do
		local body = coin:FindFirstChildWhichIsA("BasePart")
		local close = body ~= nil and (body.Position - eye).Magnitude < V.Close
		for _, d in if coin:IsA("Model") then coin:GetDescendants() else {} do
			if d:IsA("BasePart") and (close or o.hidden[d] ~= nil) then
				o.hidden[d] = close
			end
		end
	end
	for item, hide in o.hidden do
		conceal(item, hide)
		if not hide then
			o.hidden[item] = nil
		end
	end
end

---------------------------------------------------------------------
-- Abrir e fechar
---------------------------------------------------------------------

local function release(o: Open)
	if o.ended then
		return
	end
	o.ended = true
	for _, conn in o.conns do
		conn:Disconnect()
	end
	ContextActionService:UnbindAction(ACTION)
	ProximityPromptService.Enabled = o.prompts
	pcall(function()
		GuiService.TouchControlsEnabled = true
	end)
	GuiService.SelectedObject = nil
	player:SetAttribute("HandsBusy", nil)
	Wayfinder.Veil(false)
	for item in o.hidden do
		conceal(item, false)
	end
	if current == o then
		current = nil
	end
	o.gui:Destroy()
	keep(o.later)
	CodePig.SetState(now())
	CodePig.Windows()
end

function CodeGame.Close()
	local o = current
	if o then
		UISound.Play("UiClose")
		release(o)
	end
end

local function inputKind(): string
	local last = UserInputService:GetLastInputType()
	if string.sub(last.Name, 1, 7) == "Gamepad" then
		return "gamepad"
	end
	return if last == Enum.UserInputType.Touch or (UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled) then "touch" else "keyboard"
end

local function tell(o: Open, key: string, tone: string?, stay: boolean?, args: { [string]: any }?)
	o.screen.Say(Locale.T(key, args), tone, stay)
end

-- o que está escolhido, na tela e na barriga
local function paint(o: Open)
	local full = true
	for i = 1, D.Slots do
		CodePig.Paint(i, o.slots[i], nil)
		full = full and o.slots[i] ~= nil
	end
	o.screen.Slots(o.slots)
	o.screen.Ready(full)
end

local function refresh(o: Open)
	local state = now()
	if not state then
		return
	end
	if state.Day ~= o.day then -- virou a meia-noite com ela aberta
		o.day, o.slots = state.Day, {}
		tell(o, "CODE_CHANGED", nil)
		paint(o)
	elseif state.Wait then
		tell(o, "CODE_WAIT", nil, true)
	end
	o.screen.State(state)
end

local function showCard(o: Open, money: number?, result: Rules.Result?)
	local state = now()
	if o.ended or not state then
		return
	end
	o.scene, o.carded, o.busy = nil, os.clock(), true
	-- o cartão de quem abriu é para tirar foto: na barriga ficam quatro "certos", e a senha não sai na foto. Quem perdeu vê qual era
	for i = 1, D.Slots do
		CodePig.Flip(i, if state.Won then nil else tonumber(string.sub(state.Code or "", i, i)), if state.Won then 2 else nil)
	end
	o.screen.Card(state, money, result)
	if inputKind() == "gamepad" then
		GuiService.SelectedObject = o.screen.First()
	end
end

-- a pessoa saiu andando ou pulou?
local function leaving(o: Open): boolean
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.Health <= 0 or (character :: Model):GetAttribute("Knocked") == true or player:GetAttribute("Chased") == true then
		return true
	end
	local moving = humanoid.MoveDirection.Magnitude > 0.1 or humanoid.Jump
	o.walk = if moving then o.walk or os.clock() else nil
	o.still = o.still or not moving
	return o.still and (humanoid.Jump or RobberyRules.Walked(o.walk, os.clock(), Config.RobberyFX.Scene.Nudge))
end

-- o alarme da casa dela está esperando esta tela? A resposta e o espirro acabam antes, e o cartão que acabou de abrir fica Robbed segundos (depois, o botão
-- do porco o mostra de novo). Os palpites já estão no servidor
local function robbed(o: Open): boolean
	return Alarm.Waiting() and (not o.busy or (o.carded ~= nil and os.clock() - o.carded >= M.Robbed))
end

local function boom(o: Open)
	o.boom = os.clock()
	local at = CodePig.Frame() * CFrame.new(D.Rain.From[1], D.Rain.From[2], D.Rain.From[3])
	FX.Puff(at, D.Puff)
	FX.Sound("Smoke", at.Position, 0.9, 1.7)
	FX.Sound("Notas", at.Position, 1, 1)
	FX.Sound("Legendary", nil, 0.6, 1.15)
	local word = UI.burst(o.gui, "Atchim", Locale.T("CODE_ATCHIM"), M.Word, 0.24)
	word.Position = UDim2.fromScale(if UI.viewport().X > UI.viewport().Y then 0.79 else 0.5, 0.24)
	task.delay(1.1, function()
		if word.Parent then
			UI.popOut(word, 0.25)
		end
	end)
end

local function step(o: Open)
	if leaving(o) or robbed(o) then
		CodeGame.Close()
		return
	end
	veil(o)
	local scene = o.scene
	if scene and not scene.Boom and os.clock() - scene.At >= S.Atchim then
		scene.Boom = true
		boom(o)
	end
end

function CodeGame.Open(): boolean
	local state = now()
	if current or not CodePig.Ready() or not remote then
		return false
	end
	local character = player.Character
	local why = if not state then "CODE_WAIT"
		elseif (tonumber(player:GetAttribute("Tutorial")) or 0) <= Config.Tutorial.Steps then "CODE_NO_TUTORIAL"
		elseif character and (tonumber(character:GetAttribute("Carrying")) or 0) > 0 then "CODE_NO_CARRYING"
		elseif player:GetAttribute("Chased") == true then "CODE_NO_CHASED"
		else nil
	if why or not state then
		if say and why then
			say(Locale.T(why), "info")
		end
		return false
	end
	local gui = UI.create("ScreenGui", {
		Name = "AvenidaCode", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = M.DisplayOrder, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui"),
	})
	local o: Open = {
		gui = gui, screen = nil, day = state.Day, slots = {}, busy = false, carded = nil, scene = nil, boom = nil, still = false, walk = nil, hidden = {}, look = 0, back = behind(), later = nil,
		prompts = ProximityPromptService.Enabled, conns = {}, ended = false,
	}
	o.screen = CodeScreen.Build(gui, { Key = CodeGame.Key, Slot = CodeGame.Slot, Erase = CodeGame.Erase, Try = CodeGame.Try, Skip = CodeGame.Skip, Close = CodeGame.Close, Done = CodeGame.Close })
	current = o
	UISound.Play("UiOpen")
	player:SetAttribute("HandsBusy", true) -- as teclas 1 a 8 são daqui
	ProximityPromptService.Enabled = false
	pcall(function()
		GuiService.TouchControlsEnabled = false -- as teclas ocupam o lugar do direcional; para sair tem o X
	end)
	Wayfinder.Veil(true)
	local codes = { K.ButtonB, K.Space }
	for _, list in { NUMBERS, ERASE, TRY } :: { any } do
		for code in list do
			table.insert(codes, code)
		end
	end
	ContextActionService:BindActionAtPriority(ACTION, function(_, kind, input)
		local code = input.KeyCode
		if code == K.Space then
			return Enum.ContextActionResult.Pass -- pular sai daqui
		elseif kind == Enum.UserInputState.Begin then
			if code == K.ButtonB then
				CodeGame.Close()
			elseif o.carded then
				if TRY[code] then
					CodeGame.Close()
				end
			elseif o.scene then
				if TRY[code] then
					CodeGame.Skip()
				end
			elseif NUMBERS[code] then
				CodeGame.Key(NUMBERS[code])
			elseif ERASE[code] then
				CodeGame.Erase()
			elseif TRY[code] then
				CodeGame.Try()
			end
		end
		return Enum.ContextActionResult.Sink
	end, false, Enum.ContextActionPriority.High.Value + 10, table.unpack(codes))
	o.screen.SetKeys(inputKind())
	table.insert(o.conns, UserInputService.LastInputTypeChanged:Connect(function()
		o.screen.SetKeys(inputKind())
	end))
	table.insert(o.conns, RunService.PreRender:Connect(function()
		step(o)
	end))
	CodePig.Rest()
	Cutscenes.Film(function()
		return shot(o)
	end, {
		keep = KEEP, blend = if UI.lessMotion() then 0 else V.Blend, out = if UI.lessMotion() then nil else V.Out,
		setup = function(film: ScreenGui) -- aqui a pessoa joga: sem as faixas pretas, e o PULAR é o da nossa tela
			for _, name in { "BarTop", "BarBottom", "Skip" } do
				local item = film:FindFirstChild(name)
				if item and item:IsA("GuiObject") then
					item.Visible = false
				end
			end
		end,
		done = function() -- a câmera voltou por outro motivo (levou uma pancada, nasceu de novo): a tela vai junto
			release(o)
		end,
	})
	if state.Over then
		showCard(o, nil, nil)
	else
		paint(o)
		o.screen.State(state)
		if state.Wait then
			tell(o, "CODE_WAIT", nil, true)
		else
			tell(o, "CODE_HINT", nil, true)
		end
		if inputKind() == "gamepad" then
			GuiService.SelectedObject = o.screen.First()
		end
	end
	return true
end

---------------------------------------------------------------------
-- Os botões
---------------------------------------------------------------------

function CodeGame.Key(n: number)
	local o = current
	if not o or o.busy or not D.Signs[n] then
		return
	end
	local at, free = nil, nil
	for i = D.Slots, 1, -1 do
		if o.slots[i] == n then
			at = i
		elseif not o.slots[i] then
			free = i
		end
	end
	if at then -- já está lá: sai (os desenhos não se repetem)
		o.slots[at] = nil
	elseif free then
		o.slots[free] = n
		FX.Sound("Grab_Comum", nil, 0.35, 1.3 + free * 0.08)
	else
		o.screen.Shake()
		return
	end
	o.screen.Say(nil)
	paint(o)
end

function CodeGame.Slot(i: number)
	local o = current
	if o and not o.busy and o.slots[i] then
		o.slots[i] = nil
		paint(o)
	end
end

function CodeGame.Erase()
	local o = current
	if not o or o.busy then
		return
	end
	for i = D.Slots, 1, -1 do
		if o.slots[i] then
			o.slots[i] = nil
			break
		end
	end
	paint(o)
end

function CodeGame.Skip()
	local o = current
	if o and o.scene then
		CodePig.Rest() -- chama o fim da cena
	end
end

local function laugh()
	local at = CodePig.Frame().Position + Vector3.new(0, 4, 0)
	for i = 0, 3 do
		task.delay(i * S.Laugh / 4, FX.Sound, "Boing", at, 0.32, if i % 2 == 0 then 1.75 else 1.5)
	end
end

-- a cena inteira: some a tela, ele faz a dele, e vem o cartão (também se ela pular)
local function scene(o: Open, act: string, over: () -> ())
	o.screen.Stage(true)
	if act == "Sneeze" then
		o.scene = { At = os.clock(), Boom = false }
		FX.Sound("Grab_Raro", nil, 0.7, 1.35)
	else
		o.scene = { At = os.clock(), Boom = true }
		laugh()
	end
	if inputKind() == "gamepad" then
		GuiService.SelectedObject = nil
	end
	CodePig.Act(act, function()
		if not o.ended then
			over()
		end
	end)
end

-- a resposta: as quatro viram, uma por uma, na tela e na barriga
local function answer(o: Open, list: { number }, reply: any)
	local result: Rules.Result = reply.Result
	for i, mark in result.Marks do
		o.screen.Flip(i, list[i], mark)
		CodePig.Flip(i, list[i], mark)
		FX.Sound("Grab_Comum", nil, 0.8, 0.8 + i * RISE + TONE[mark])
		if mark == 2 then -- o verde brilha
			FX.Sound("Grab_Raro", nil, 0.3, 0.9 + i * RISE)
		end
		task.wait(S.Flip)
		if o.ended then
			return
		end
	end
	task.wait(S.Read)
	if o.ended then
		return
	end
	keep(reply.State)
	local state = now()
	if not state then
		return
	end
	o.screen.State(state)
	if result.Over then
		scene(o, if result.Won then "Sneeze" else "Laugh", function()
			showCard(o, tonumber(reply.Money), result)
		end)
		return
	end
	-- não abriu: ele ri (ou engole seco, se foi por pouco), e as teclas já valem. O que ficou verde continua no lugar
	o.slots = {}
	for i, mark in result.Marks do
		o.slots[i] = if mark == 2 then list[i] else nil
	end
	o.screen.Slots(o.slots)
	o.screen.Busy(false)
	o.screen.Ready(false)
	o.busy = false
	if result.Near then
		FX.Sound("Boing", CodePig.Frame().Position, 0.5, 0.55)
	else
		laugh()
	end
	CodePig.Act(if result.Near then "Gulp" else "Laugh")
end

function CodeGame.Try()
	local o = current
	if not o or o.busy or not remote then
		return
	end
	local list = {}
	for i = 1, D.Slots do
		local sign = o.slots[i]
		if not sign then
			tell(o, "CODE_HINT", nil)
			o.screen.Shake()
			return
		end
		list[i] = sign
	end
	o.busy = true
	o.screen.Say(nil)
	o.screen.Busy(true)
	local reply: any, answered = nil, false
	task.spawn(function()
		local ok, got = pcall(remote.InvokeServer, remote, o.day, list)
		reply, answered = if ok then got else nil, true
	end)
	local started = os.clock()
	while not answered and not o.ended and os.clock() - started < M.Wait do
		task.wait()
	end
	if o.ended then
		return
	elseif type(reply) == "table" and reply.Ok and type(reply.Result) == "table" then
		answer(o, list, reply)
		return
	end
	-- não valeu: nada foi gasto
	o.busy = false
	o.screen.Busy(false)
	UISound.Play("UiDeny")
	o.screen.Shake()
	if type(reply) == "table" then
		keep(reply.State)
		refresh(o)
	end
	local why = type(reply) == "table" and reply.Why
	if why ~= "CODE_CHANGED" then
		tell(o, if type(why) == "string" then why else "CODE_OOPS", "bad")
	end
end

---------------------------------------------------------------------

function CodeGame.SetSnapshot(state: any)
	if type(state) ~= "table" then
		return
	end
	local o = current
	if o and o.busy then
		o.later = state -- a resposta do palpite traz o State dela: este mostraria o fim antes da hora
		return
	end
	keep(state)
	if o then
		refresh(o)
	else
		CodePig.SetState(state)
		CodePig.Windows()
	end
end

function CodeGame.Start(toast: ((string, string?) -> ())?)
	say = toast
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	remote = remotes:WaitForChild("DailyCode", 30) :: RemoteFunction?
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt, who: Player)
		if who == player and prompt.Name == "CodePrompt" then
			CodeGame.Open()
		end
	end)
	CodePig.SetState(now())
	CodePig.Start()
end

return CodeGame
