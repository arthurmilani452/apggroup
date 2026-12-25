--[[
	CofraoGame (ModuleScript em StarterPlayer > StarterPlayerScripts): o golpe do Banco Cofrão na tela deste jogador. Quem decide é o servidor
	(Game/Cofrao): o estado chega pelos atributos do modelo (CofraoWorld.View). Aqui se escolhe o que mostrar, uma contagem por vez, na placa do
	CofraoScreen, sempre no mesmo lugar, em cima das armas:
	  furando          perto da porta: quanto falta, o calor e o ESFRIAR (o botão, o E ou o X do controle; pede pelo remoto Cofrao)
	  cofre aberto     os segundos até a porta fechar e o que já está no malote (ou o que falta a quem não pode levar nada)
	  descansando      na frente do banco: BANCO ABRE EM 4:32
	E as duas cenas, com o PULAR; a câmera sempre volta:
	  a porta          as trancas, o volante e a luz dourada, para quem está nela
	  o tubo           Event "CofraoTube" { Seconds }: engolida, a pessoa dá a volta no cano; Event "CofraoSpit" { Velocity }: cuspida na praça. O
	                   corpo é dela de novo quando sai: é a tela dela que lhe dá o voo
	Menos movimento: nenhuma cena; no tubo, a tela escurece até a pessoa estar na praça.
	  • CofraoGame.Start(toast)   toast(texto, tipo) é o aviso de sempre
]]

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local CofraoRules = require(Shared:WaitForChild("CofraoRules"))
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local CofraoPiles = require(script.Parent:WaitForChild("CofraoPiles"))
local CofraoScreen = require(script.Parent:WaitForChild("CofraoScreen"))
local CofraoWorld = require(script.Parent:WaitForChild("CofraoWorld"))
local Cutscenes = require(script.Parent:WaitForChild("Cutscenes"))
local FX = require(script.Parent:WaitForChild("FX"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local UISound = require(script.Parent:WaitForChild("UISound"))
local Wayfinder = require(script.Parent:WaitForChild("Wayfinder"))

local CofraoGame = {}

local C = Config.Cofrao
local L = Config.CofraoLook
local T = L.Tube
local ACTION = "AvenidaCofraoCool"
local LATE = 2 -- s: a viagem do tubo passou disto da hora e o servidor não avisou a saída: a tela devolve tudo
local KEEP = { AvenidaCinema = true, AvenidaAlarmEdge = true } -- o que fica na tela durante as cenas
local player = Players.LocalPlayer

-- a viagem pelo tubo: From = de onde o ralo puxa (no quadro do prédio); Out = quando o servidor avisou a saída (os.clock)
type Trip = { Bank: any, Root: BasePart, From: Vector3, Start: number, Seconds: number, Out: number? }

local gui: ScreenGui? = nil
local plate: any = nil
local remote: any = nil -- o Remotes.Cofrao: "Cool" e "Grab"
local toast: ((string, string?) -> ())? = nil
local phaseWas: string? = nil
local filming = false -- uma das cenas daqui está com a câmera
local skips = 0 -- quantas vezes pulou a cena da porta nesta visita
local since, called = 0, false -- a furadeira começou; e o "chame a turma" dela já foi
local seen: Vector3? = nil -- onde a pessoa estava, no quadro do prédio, enquanto o corpo era dela
local trip: Trip? = nil
local foot: number? = nil -- o pé da placa, em pixels
local bound = false
local second = 0

local function vec(v: { number }): Vector3
	return Vector3.new(v[1], v[2], v[3])
end

local function tell(key: string, kind: string)
	if toast then
		toast(Locale.T(key), kind)
	end
end

local function body(): (Model?, BasePart?, Humanoid?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return character, if root and root:IsA("BasePart") then root else nil, humanoid
end

---------------------------------------------------------------------
-- O ESFRIAR
---------------------------------------------------------------------

local function cool(key: boolean)
	local view = CofraoWorld.View()
	if not view or view.Phase ~= "Drilling" or plate.Which() ~= "Drill" then
		return
	end
	local now = Workspace:GetServerTimeNow()
	local _, heat, boil = CofraoWorld.Heat(view, now)
	local ok = not boil and CofraoRules.Zone(heat) ~= "Green"
	if ok then
		remote:FireServer("Cool")
		CofraoWorld.Cooled(now)
	end
	plate.Press(ok)
	if key then
		UISound.Play(if ok then "UiPress" else "UiDeny") -- (o botão da tela já tem o som dele)
	end
end

local function grab(i: number)
	remote:FireServer("Grab", i)
end

-- a tecla só é dele com a placa da furadeira na tela
local function bind(on: boolean)
	if on == bound then
		return
	end
	bound = on
	if on then
		ContextActionService:BindActionAtPriority(ACTION, function(_, state: Enum.UserInputState)
			if state == Enum.UserInputState.Begin then
				cool(true)
			end
			return Enum.ContextActionResult.Sink
		end, false, Enum.ContextActionPriority.High.Value + 10, Enum.KeyCode.E, Enum.KeyCode.ButtonX)
	else
		ContextActionService:UnbindAction(ACTION)
	end
end

local function inputKind(): string
	local lastInput = UserInputService:GetLastInputType()
	if string.sub(lastInput.Name, 1, 7) == "Gamepad" then
		return "gamepad"
	end
	return if lastInput == Enum.UserInputType.Touch or (UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled) then "touch" else "keyboard"
end

---------------------------------------------------------------------
-- As cenas
---------------------------------------------------------------------

-- a câmera de uma cena; free() roda uma vez, em qualquer fim. No celular o PULAR vai para o alto, longe do pulo do Roblox
local function film(at: () -> (CFrame?, number?), extra: any, free: () -> ()): boolean
	local size = UI.viewport()
	filming = true
	Wayfinder.Veil(true)
	extra.keep, extra.high = KEEP, UserInputService.TouchEnabled and math.min(size.X, size.Y) <= 500
	extra.done = function()
		filming = false
		Wayfinder.Veil(false)
		free()
	end
	local on = Cutscenes.Film(at, extra)
	if not on then
		filming = false
		Wayfinder.Veil(false)
	end
	return on
end

local function doorScene(b: any)
	local character, _, humanoid = body()
	if UI.lessMotion() or skips >= L.Scene.Skips or filming or not (character and humanoid) then
		return
	end
	local health = humanoid.Health
	film(function(): (CFrame?, number?)
		local view = CofraoWorld.View()
		local left = if view then view.Until - Workspace:GetServerTimeNow() else 0
		-- apanhou, caiu ou a porta acabou de abrir: a câmera volta na hora
		if not view or view.Phase ~= "Opening" or left <= 0 or humanoid.Health < health - 0.5 or character:GetAttribute("Knocked") == true then
			return nil
		end
		local size = UI.viewport()
		local eye, look, lens = CofraoRules.Shot(C.Scene - left, size.X / math.max(size.Y, 1))
		return CFrame.lookAt(b.Frame * vec(eye), b.Frame * vec(look)), lens
	end, {
		blend = L.Scene.Blend, out = L.Scene.Out,
		skip = function()
			skips += 1
		end,
	}, function() end)
end

-- saiu do tubo: a câmera atrás da pessoa, olhando para a rua, que é para onde ela corre
local function face(t: Trip)
	local camera = Workspace.CurrentCamera
	if camera and t.Root.Parent then
		local focus = t.Root.Position + Vector3.new(0, 1.5, 0)
		camera.CFrame = CFrame.lookAt(focus - t.Bank.Frame.LookVector * 12 + Vector3.new(0, 5, 0), focus)
	end
end

local function late(t: Trip): boolean
	return trip ~= t or not t.Root.Parent or os.clock() - t.Start > t.Seconds + LATE
end

-- sem a cena (menos movimento, ou pulou no meio): a tela escurece, e clareia com a pessoa já na praça
local function dark(t: Trip)
	local cover = UI.create("Frame", { Name = "Dark", Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.new(0, 0, 0), BackgroundTransparency = 1, BorderSizePixel = 0, ZIndex = 20, Skin = false, Parent = gui })
	TweenService:Create(cover, TweenInfo.new(T.Fade), { BackgroundTransparency = 0 }):Play()
	task.spawn(function()
		while not t.Out and not late(t) do
			task.wait()
		end
		face(t)
		TweenService:Create(cover, TweenInfo.new(T.Fade * 2), { BackgroundTransparency = 1 }):Play()
		task.wait(T.Fade * 2)
		cover:Destroy()
	end)
end

-- o corpo e a câmera dentro do cano, s segundos depois de engolida (tudo no quadro do prédio)
local function ride(t: Trip, s: number): (CFrame, CFrame, number)
	if s < T.Suck then
		-- vista de dentro do cofre: o ralo puxa a pessoa de onde ela estava, rodando
		local u = (s / T.Suck) ^ 2
		local x, y, z = CofraoRules.Tube(0)
		local at = t.From:Lerp(Vector3.new(x, y, z), u) + Vector3.new(0, math.sin(u * math.pi) * 2, 0)
		return CFrame.new(at) * CFrame.Angles(-u * 1.2, u * 9, 0), CFrame.lookAt(vec(T.From), at:Lerp(Vector3.new(x, y + 2, z), 0.6)), T.Lens[1]
	end
	-- dentro do cano, atrás dela. O alto da câmera vira junto com a curva: subindo, o "teto" é o lado de trás
	local u = math.clamp((s - T.Suck) / (t.Seconds - T.Suck), 0, 1)
	local k = u ^ 1.25
	local function along(share: number): (Vector3, Vector3)
		local x, y, z, dx, dy, dz = CofraoRules.Tube(share)
		return Vector3.new(x, y, z), Vector3.new(dx, dy, dz)
	end
	local at, way = along(k)
	local eye, back = along(k - T.Behind)
	local look = along(k + T.Ahead)
	if (look - eye).Magnitude < 1 then
		look = eye + way
	end
	local pose = CFrame.lookAlong(at, way, Vector3.new(-math.max(way.Y, 0), 1 - math.abs(way.Y), 0)) * CFrame.Angles(-math.pi / 2, u * T.Roll * 2 * math.pi, 0) -- de cabeça, girando
	return pose, CFrame.lookAt(eye, look, Vector3.new(-math.max(back.Y, 0), 1.02 - math.abs(back.Y), 0)), T.Lens[1] + (T.Lens[2] - T.Lens[1]) * u
end

local function tubeScene(seconds: number)
	local b = CofraoWorld.Bank()
	local _, root = body()
	if not (b and root) then
		return
	end
	local t: Trip = { Bank = b, Root = root, From = seen or b.Frame:PointToObjectSpace(root.Position), Start = os.clock(), Seconds = math.clamp(seconds, T.Suck + 0.2, 12), Out = nil }
	trip = t
	FX.Sound("SewerIn", nil, 0.8, 1.25)
	if UI.lessMotion() or filming then
		dark(t)
		return
	end
	local flash: Frame? = nil
	local on = film(function(): (CFrame?, number?)
		if late(t) then
			return nil
		end
		local out = t.Out
		if not out then
			local s = os.clock() - t.Start
			local pose, camera, lens = ride(t, s)
			t.Root.CFrame = b.Frame * pose -- (só nesta tela: no servidor ela espera parada, dentro do cano)
			if flash then
				flash.BackgroundTransparency = 1 - 0.9 * math.clamp((s - t.Seconds) / T.Fade + 1, 0, 1)
			end
			return b.Frame * camera, lens
		end
		-- cuspida: a câmera da praça vê a boca do tubo e a acompanha no voo
		local s = os.clock() - out
		if flash then
			flash.BackgroundTransparency = 0.1 + 0.9 * math.clamp(s / T.Fade, 0, 1)
		end
		if s > T.Out.After then
			return nil
		end
		local look = vec(T.Out.Look):Lerp(b.Frame:PointToObjectSpace(t.Root.Position), math.clamp(s / T.Out.After, 0, 1) * 0.7)
		return b.Frame * CFrame.lookAt(vec(T.Out.At), look), T.Out.Lens
	end, {
		blend = 0,
		setup = function(screen: ScreenGui)
			flash = UI.create("Frame", { Name = "Flash", Size = UDim2.fromScale(1, 1), BackgroundColor3 = Color3.fromRGB(255, 244, 214), BackgroundTransparency = 1, BorderSizePixel = 0, ZIndex = 0, Skin = false, Parent = screen })
		end,
		skip = function()
			if not t.Out then
				dark(t)
			end
		end,
	}, function()
		face(t)
	end)
	if not on then
		dark(t)
	end
end

-- o voo: o corpo volta a ser desta tela uns instantes depois do aviso; até ser, a velocidade é escrita de novo a cada quadro, já com a queda
local function spat(velocity: Vector3)
	local t = trip
	if not t then
		return
	end
	t.Out = os.clock()
	local out = C.Tube.Out
	local mouth = t.Bank.Frame * CFrame.new(out[1], out[2], out[3] - C.Tube.Clear)
	local began: number? = nil
	local conn: RBXScriptConnection
	conn = RunService.Heartbeat:Connect(function()
		local clock = os.clock()
		local character, root, humanoid = body()
		if root ~= t.Root or clock - (t.Out :: number) > LATE or (began and clock - began > T.Hold) or (character :: Model):GetAttribute("Knocked") == true then
			conn:Disconnect()
			return
		elseif root.Anchored then
			return
		end
		if not began then
			began = clock
			root.CFrame = mouth
			if humanoid then
				humanoid:ChangeState(Enum.HumanoidStateType.Freefall)
			end
		end
		root.AssemblyLinearVelocity = velocity - Vector3.new(0, Workspace.Gravity * (clock - (began :: number)), 0)
	end)
end

---------------------------------------------------------------------
-- O que a placa mostra
---------------------------------------------------------------------

local function wanted(phase: string, at: Vector3?, opens: number): string?
	if filming or not at then
		return nil
	end
	local street = Vector3.new(at.X, 0, at.Z).Magnitude -- até a porta da rua
	if phase == "Drilling" then
		-- quem já está com ela só a perde um passo além do que o servidor aceita
		local reach = Vector3.new(at.X - C.Door.Foot[1], 0, at.Z - C.Door.Foot[3]).Magnitude
		local stays = plate.Which() == "Drill" and reach <= C.Drill.Near + L.Stay
		return if stays or CofraoRules.AtDoor(at.X, at.Y, at.Z) then "Drill" else nil
	elseif phase == "Open" then
		return if street <= L.Watch or CofraoRules.InVault(at.X, at.Y, at.Z) then "Clock" else nil
	end
	return if opens > 0 and street <= L.Rest.Far then "Rest" else nil
end

local function step(dt: number)
	local b = CofraoWorld.Bank()
	local view = CofraoWorld.View()
	if not (b and view) then
		plate.Show(nil)
		bind(false)
		return
	end
	local now = Workspace:GetServerTimeNow()
	local phase, left = view.Phase, view.Until - now
	local _, root = body()
	local at = if root then b.Frame:PointToObjectSpace(root.Position) else nil
	if root and not root.Anchored then
		seen = at
	end
	CofraoPiles.Step(b, phase, left, grab)

	local was = plate.Which()
	if phase ~= phaseWas then
		local from = phaseWas
		phaseWas = phase
		if phase == "Drilling" then
			since, called = now, false
		elseif phase == "Opening" and was == "Drill" then
			doorScene(b)
		elseif phase == "Open" and from == "Opening" and at and CofraoRules.InLobby(at.X, at.Y, at.Z) then
			tell("COFRAO_OPEN", "good")
		end
	end
	local opens = (tonumber(b.Register and b.Register:GetAttribute("ReopenAt")) or 0) - now
	local which = wanted(phase, at, opens)
	plate.Show(which);
	(gui :: ScreenGui):SetAttribute("Playing", filming or which == "Drill" or which == "Clock")
	bind(which == "Drill")
	if not which then
		foot = nil
		return
	end

	-- o pé da placa: em cima das armas; se o fôlego aparece, ela sobe para dar o lugar dele
	local goal = Hud.Ledge() - L.Plate.Gap * UI.currentScale()
	local y = if foot and which == was then foot + (goal - foot) * math.min(1, dt * 14) else goal
	foot = if math.abs(y - goal) < 0.5 then goal else y
	plate.Place(Hud.Screen(), foot)

	local count = opens
	if which == "Drill" then
		local progress, heat, boil = CofraoWorld.Heat(view, now)
		count = CofraoRules.Left(view, now)
		plate.Drill(count, progress, heat, view.Crew, boil)
		-- sozinho, com mais gente no servidor: uma vez por furadeira, a dica
		if not called and now - since > 1.5 then
			called = true
			if view.Crew <= 1 and #Players:GetPlayers() > 1 then
				tell("COFRAO_HELP", "info")
			end
		end
	elseif which == "Clock" then
		count = left
		plate.Clock(left, C.Open, CofraoPiles.Mask(), player:GetAttribute("CofraoBarred"))
	else
		plate.Rest(opens)
	end
	-- os últimos segundos fazem tique, baixinho
	local n = math.ceil(count)
	if n ~= second then
		second = n
		if n > 0 and n <= L.Plate.Hurry then
			UISound.Play("UiTab")
		end
	end
end

function CofraoGame.Start(say: (string, string?) -> ())
	local heists = Workspace:WaitForChild("BigHeists", 30)
	if not (heists and heists:WaitForChild(C.Id, 30)) then
		return -- a zona 6 ainda está fechada
	end
	toast = say
	local remotes = ReplicatedStorage:WaitForChild("Remotes")
	remote = remotes:WaitForChild("Cofrao")
	gui = UI.create("ScreenGui", { Name = "AvenidaCofrao", ResetOnSpawn = false, IgnoreGuiInset = true, DisplayOrder = L.DisplayOrder, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = player:WaitForChild("PlayerGui") })
	plate = CofraoScreen.Build(gui :: ScreenGui, function()
		cool(false)
	end)
	plate.Keys(inputKind())
	UserInputService.LastInputTypeChanged:Connect(function()
		plate.Keys(inputKind())
	end)
	remotes:WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
		if kind == "CofraoTube" and type(data) == "table" then
			tubeScene(tonumber(data.Seconds) or C.Tube.Seconds)
		elseif kind == "CofraoSpit" and type(data) == "table" and typeof(data.Velocity) == "Vector3" then
			spat(data.Velocity)
		end
	end)
	local warned = false
	RunService.Heartbeat:Connect(function(dt: number)
		local ok, err = pcall(step, dt)
		if not ok and not warned then
			warned = true
			warn("[CofraoGame]", err)
		end
	end)
end

return CofraoGame
