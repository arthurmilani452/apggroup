--[[
	HackGame (ModuleScript em StarterPlayer > StarterPlayerScripts): o desafio das travas da vitrine do Lendário na tela deste jogador. O servidor
	(Game/Hacker) sorteia, conta o tempo e decide; aqui se mostra o que ele manda e se devolve cada toque. A conta é a mesma dos dois lados
	(HackRules), então o acerto aparece na hora do toque, sem esperar a rede:
	  Event "HackRound" { id, shop, lock, locks, first, ... }   abre o aparelho (ou começa a próxima trava); o resto é o HackRules.View
	  Event "HackNext"  { id, step }                 o servidor contou o acerto: o passo de agora
	  Event "HackDown"  { id, lock, locks }          venceu a rodada: a trava estourou
	  Event "HackFail"  { id, reason, retry }        errou ou demorou; retry = quando começa a próxima (relógio do servidor; 0 = acabou)
	  Event "HackEnd"   { reason }                   fecha: "open" comemora antes
	  HackKey (id, step, a, b?)                      a resposta; (id, "stop") = fechou no X
	Bate no verde: E, espaço, clique ou A do controle. Pisca-pisca: 1 a 4 ou X Y B A. Fios: 1 a 5 ou X Y B A R1. No celular, os botões da tela.
	O boneco, a vitrine e a câmera são de outros (RobStage, RobCase, VaultLock, RobberyScene): sem eles o desafio funciona igual.
	Ninguém fica preso: andar de verdade (mais que Config.RobberyFX.Scene.Nudge s) ou pular larga o aparelho na hora, como o X, e as travas que já
	soltaram esperam a volta. Com segurança chegando (RobberyScene.Danger) o aparelho avisa em vermelho; levou uma pancada, o servidor o tira da mão.
	Enquanto o aparelho está aberto a barra das armas (atributo HandsBusy do jogador) e os botões de E do mapa somem; os dois voltam em qualquer fim, inclusive se o servidor sumir.
	  • HackGame.Start()
	  • HackGame.On(kind, data)   uma mensagem do servidor (as conferências também usam)
	  • HackGame.Key(n)           o toque no botão n
]]

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local HackRules = require(Shared:WaitForChild("HackRules"))
local Locale = require(Shared:WaitForChild("Locale"))
local RobberyRules = require(Shared:WaitForChild("RobberyRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local HackScreen = require(script.Parent:WaitForChild("HackScreen"))
local RobberyScene = require(script.Parent:WaitForChild("RobberyScene"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))

local HackGame = {}

local H = Config.Hacker
local M = H.UI
local ACTION = "AvenidaHackKeys"
local K = Enum.KeyCode
local NUMBERS = { [K.One] = 1, [K.Two] = 2, [K.Three] = 3, [K.Four] = 4, [K.Five] = 5, [K.KeypadOne] = 1, [K.KeypadTwo] = 2, [K.KeypadThree] = 3, [K.KeypadFour] = 4, [K.KeypadFive] = 5, [K.ButtonX] = 1, [K.ButtonY] = 2, [K.ButtonB] = 3, [K.ButtonA] = 4, [K.ButtonR1] = 5 }
local HIT = { [K.E] = 1, [K.Space] = 1, [K.ButtonA] = 1, [K.ButtonX] = 1 }
local TITLES = { Dial = "HACK_DIAL", Lights = "HACK_LIGHTS", Wires = "HACK_WIRES" }
local TONES = { 0.84, 1, 1.18, 1.4, 1.6 } -- cada luz e cada fio tem a sua nota
local SAME = 0.05 -- o mesmo botão de novo em menos que isto (s) é o mesmo dedo: no celular o botão e a área de toque dele podem avisar os dois

type Open = {
	screen: any,
	gui: ScreenGui,
	round: any, -- a rodada de agora, montada do que o servidor mandou (nil = entre duas rodadas)
	id: number,
	locks: number, -- quantas travas
	plugged: boolean, -- o fio já está na tomada: a primeira rodada começou
	pad: number?, -- Lights: a luz acesa na demonstração
	ready: boolean, -- os botões já valem
	wire: number?, -- Wires: o fio da vez
	key: number, -- o último botão apertado, e quando (os.clock)
	keyAt: number,
	doubt: number, -- achei que errou: até quando espero o servidor dizer
	retry: number, -- quando começa a próxima (0 = não há)
	alive: number, -- a última mensagem do servidor (os.clock)
	still: boolean, -- a pessoa já parou uma vez com ele aberto (quem tocou correndo não larga por isso)
	walk: number?, -- desde quando ela anda (os.clock)
	looked: number, -- a última olhada em volta, atrás de segurança (os.clock)
	ended: boolean,
	prompts: boolean,
	conns: { RBXScriptConnection },
}

local current: Open? = nil
local remote: RemoteEvent? = nil

local function clock(): number
	return Workspace:GetServerTimeNow()
end

---------------------------------------------------------------------
-- Abrir e fechar
---------------------------------------------------------------------

-- devolve a barra das armas, os prompts e as teclas: roda uma vez só, em qualquer fim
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
	Players.LocalPlayer:SetAttribute("HandsBusy", nil)
end

local function close(o: Open, after: number)
	release(o)
	if current == o then
		current = nil
	end
	task.delay(after, function()
		if o.gui.Parent then
			UI.popOut(o.screen.Root, M.Close)
			task.delay(M.Close + 0.05, function()
				o.gui:Destroy()
			end)
		end
	end)
end

local function inputKind(): string
	local last = UserInputService:GetLastInputType()
	if string.sub(last.Name, 1, 7) == "Gamepad" then
		return "gamepad"
	end
	return if last == Enum.UserInputType.Touch or (UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled) then "touch" else "keyboard"
end

local function say(o: Open, key: string, tone: string?, args: { [string]: any }?)
	o.screen.Say(Locale.T(key, args), tone)
end

-- o próximo fio, da esquerda para a direita, que ainda não tem par
local function nextWire(round: any): number?
	for i in round.Top do
		if not round.Linked[i] then
			return i
		end
	end
	return nil
end

---------------------------------------------------------------------
-- O toque
---------------------------------------------------------------------

function HackGame.Key(n: number)
	local o = current
	if not o or o.ended or not remote then
		return
	end
	local round = o.round
	local now = clock()
	if not round or round.Done or not o.ready or o.doubt > now or (n == o.key and os.clock() - o.keyAt < SAME) then
		return
	end
	o.key, o.keyAt = n, os.clock()
	local kind, step = round.Kind, round.Step
	local a: number, b: number? = n, nil
	if kind == "Dial" then
		if n ~= 1 then
			return
		end
		a = now
	elseif kind == "Wires" then
		if not round.Bottom[n] or not o.wire then
			return
		end
		a, b = o.wire :: number, n
	elseif n > H.Lights.Pads then
		return
	end
	local result = HackRules.Answer(round, step, a, b, now)
	if result == "bad" or result == "stale" then
		return
	end
	remote:FireServer(o.id, step, a, b)
	o.screen.Press(n)
	if result == "next" or result == "won" then
		if kind == "Dial" then
			o.screen.Hit(step)
			FX.Sound("Hit_TacoAluminio", nil, 0.5, 1 + 0.12 * step)
		elseif kind == "Lights" then
			o.screen.Flash(n)
			FX.Sound("Grab_Comum", nil, 0.7, TONES[n])
			task.delay(0.16, function()
				if current == o and o.round == round and not o.ended then
					o.screen.Flash(nil)
				end
			end)
		else
			o.screen.Link(a, n)
			o.wire = nextWire(round)
			o.screen.Pick(o.wire)
			FX.Sound("Tracer", nil, 0.6, TONES[step] or 1)
		end
	elseif result == "wrong" then
		-- quem decide é o servidor: a tela só segura os botões até ele falar
		round.Done, round.Step = false, step
		o.doubt = now + 0.8
	end
end

---------------------------------------------------------------------
-- O aparelho
---------------------------------------------------------------------

-- o que a pessoa tem de fazer agora
local function order(o: Open)
	local kind = o.round.Kind
	say(o, if kind == "Lights" then "HACK_LIGHTS_SHOW" else TITLES[kind])
end

-- a demonstração das luzes: qual está acesa em `now` (nil = nenhuma)
local function demo(round: any, now: number): number?
	local L = H.Lights
	local t = now - round.Start
	if t < 0 then
		return nil
	end
	local beat = L.Flash + L.Rest
	local i = math.floor(t / beat) + 1
	return if round.Order[i] and t - (i - 1) * beat < L.Flash then round.Order[i] else nil
end

local function stop()
	local o = current
	if o and remote then
		remote:FireServer(o.id, "stop")
		close(o, 0) -- não espera a resposta
	end
end

-- a pessoa saiu andando ou pulou?
local function leaving(o: Open): boolean
	local character = Players.LocalPlayer.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid then
		return false
	end
	local moving = humanoid.MoveDirection.Magnitude > 0.1 or humanoid.Jump
	o.walk = if moving then o.walk or os.clock() else nil
	o.still = o.still or not moving
	return o.still and (humanoid.Jump or RobberyRules.Walked(o.walk, os.clock(), Config.RobberyFX.Scene.Nudge))
end

local function step(o: Open)
	if leaving(o) then
		stop()
		return
	end
	if os.clock() - o.looked >= M.Look then
		o.looked = os.clock()
		o.screen.Warn(RobberyScene.Danger())
	end
	local now = clock()
	local round = o.round
	if round then
		if not o.plugged and now >= round.Start then
			o.plugged = true
			order(o)
		end
		o.screen.SetTime((round.Stop - math.max(now, HackRules.ShownAt(round))) / round.Seconds)
		if round.Kind == "Dial" then
			o.screen.SetPointer(HackRules.Pointer(round, now))
			o.ready = now >= round.Start
		elseif round.Kind == "Lights" then
			local shown = HackRules.ShownAt(round)
			if now < shown then
				local pad = demo(round, now)
				if pad ~= o.pad then
					o.pad = pad
					o.screen.Flash(pad)
					if pad then
						FX.Sound("Grab_Comum", nil, 0.7, TONES[pad])
					end
				end
			elseif not o.ready then
				o.ready, o.pad = true, nil
				o.screen.Flash(nil)
				o.screen.SetPads(true)
				say(o, "HACK_LIGHTS")
			end
		else
			o.ready = now >= round.Start
		end
	elseif o.retry > 0 then
		local left = math.max(0, math.ceil(o.retry - now))
		say(o, "HACK_RETRY", "bad", { n = left })
		o.screen.SetTime(1 - math.clamp((o.retry - now) / H.Retry, 0, 1))
	end
	-- o servidor não avisou o fim: ninguém fica preso na tela
	local limit = if round then round.Stop + H.Slack + M.Grace - now else 0
	if (round and limit < 0) or (not round and os.clock() - o.alive > H.Retry + M.Grace + 2) then
		close(o, 0)
	end
end

local function open(): Open
	local gui = UI.create("ScreenGui", {
		Name = "AvenidaHacker", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = M.DisplayOrder, ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
		Parent = Players.LocalPlayer:WaitForChild("PlayerGui"),
	})
	local o: Open = {
		screen = HackScreen.Build(gui, HackGame.Key, stop), gui = gui, round = nil, id = 0, locks = 0, plugged = false, pad = nil, ready = false,
		wire = nil, key = 0, keyAt = 0, doubt = 0, retry = 0, alive = os.clock(), still = false, walk = nil, looked = 0, ended = false, prompts = ProximityPromptService.Enabled, conns = {},
	}
	current = o
	Players.LocalPlayer:SetAttribute("HandsBusy", true) -- as teclas 1 a 5 são daqui
	ProximityPromptService.Enabled = false
	local codes = {}
	for _, list in { NUMBERS, HIT } do
		for code in list do
			if not table.find(codes, code) then
				table.insert(codes, code)
			end
		end
	end
	ContextActionService:BindActionAtPriority(ACTION, function(_, state, input)
		local round = o.round
		local key = if round and round.Kind == "Dial" then HIT[input.KeyCode] else NUMBERS[input.KeyCode]
		if key and state == Enum.UserInputState.Begin then
			HackGame.Key(key)
		end
		return Enum.ContextActionResult.Sink -- o espaço não pula e o 1 não puxa a arma enquanto o aparelho está aberto
	end, false, Enum.ContextActionPriority.High.Value + 10, table.unpack(codes))
	o.screen.SetKeys(inputKind())
	table.insert(o.conns, UserInputService.LastInputTypeChanged:Connect(function()
		o.screen.SetKeys(inputKind())
	end))
	table.insert(o.conns, RunService.PreRender:Connect(function()
		step(o)
	end))
	return o
end

---------------------------------------------------------------------
-- O que o servidor manda
---------------------------------------------------------------------

local function onRound(data: any)
	local kind, level = data.kind, tonumber(data.level)
	if not TITLES[kind] or not level or not tonumber(data.start) or not tonumber(data.stop) then
		return
	end
	UISound.Play("UiOpen")
	local o: Open = current or open()
	o.alive, o.retry, o.doubt, o.ready, o.pad = os.clock(), 0, 0, false, nil
	o.id, o.locks = data.id, data.locks
	o.round = {
		Kind = kind, Level = level, Start = data.start, Stop = data.stop, Seconds = data.seconds, Total = data.total, Step = 1, Done = false,
		Bands = data.bands, Order = data.order, Top = data.top, Bottom = data.bottom, Linked = if kind == "Wires" then {} else nil,
	}
	o.wire = if kind == "Wires" then 1 else nil
	o.screen.SetRound(data)
	o.screen.SetLocks(o.locks, data.lock - 1)
	if o.plugged then
		order(o)
	else
		say(o, "HACK_PLUG") -- o tempo de o boneco plugar o fio
	end
	if kind == "Lights" then
		o.screen.SetPads(false)
	elseif kind == "Wires" then
		o.screen.Pick(1)
	end
end

function HackGame.On(kind: any, data: any)
	if type(data) ~= "table" then
		return
	end
	if kind == "HackRound" then
		onRound(data)
		return
	end
	local o = current
	if not o then
		return
	end
	o.alive = os.clock()
	if kind == "HackNext" and data.id == o.id and o.round then
		o.doubt = 0
		o.round.Step = math.max(o.round.Step, tonumber(data.step) or 0)
	elseif kind == "HackDown" and data.id == o.id then
		o.round = nil
		local done, left = data.lock, data.locks - data.lock
		o.screen.Rest(true)
		o.screen.SetLocks(o.locks, done)
		if left > 0 then
			say(o, if left == 1 then "HACK_DOWN_3" elseif done == 1 then "HACK_DOWN_1" else "HACK_DOWN_2", "good")
		end
		FX.Sound("Grab_Raro", nil, 0.8, 0.9 + 0.1 * done)
	elseif kind == "HackFail" and data.id == o.id then
		o.round, o.retry = nil, tonumber(data.retry) or 0
		o.screen.Fail()
		say(o, if data.reason == "late" then "HACK_LATE" else "HACK_WRONG", "bad")
		FX.Sound("Dizzy", nil, 0.8)
		local again = o.retry
		o.retry = 0
		task.delay(1.1, function()
			if current == o and not o.round then
				o.retry = again -- primeiro o "Deu ruim!", depois a contagem
			end
		end)
	elseif kind == "HackEnd" then
		o.round, o.retry = nil, 0
		if data.reason == "open" then
			o.screen.Win()
			say(o, "HACK_OPEN", "good")
			FX.Sound("LevelUp", nil, 0.9)
			close(o, M.Win) -- some logo: a vitrine está abrindo lá em cima
		else
			close(o, if data.reason == "idle" then 0.9 else 0)
		end
	end
end

function HackGame.Start()
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	remote = remotes:WaitForChild("HackKey") :: RemoteEvent
	remotes:WaitForChild("Event").OnClientEvent:Connect(HackGame.On)
end

return HackGame
