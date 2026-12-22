--[[
	AttackInput (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Pede o ataque ao servidor e mostra o balanço da arma. A tela só pede ("ataquei, mirei aqui"); o servidor decide.
	  • PC: clique esquerdo (que a interface não usou). Com arma na mão, o Activated da ferramenta; sem ferramenta, Soco.
	  • Celular: botão ATACAR grande, em cima do botão de pulo; mira no centro da câmera.
	  • Balanço: animação do Config.Animations se tiver ID; senão um tween rápido da ferramenta (Grip) ou do braço.
	  • Evento "Knockback": o servidor manda o empurrão e a tela da vítima aplica na raiz do personagem.
	  • Evento "Launch": o trampolim (o servidor conferiu quem, onde e o intervalo) manda a velocidade para cima e a tela de
	    quem pulou a põe na raiz (Formulas.LaunchSpeed confere a mensagem), do mesmo jeito: o cliente é dono do corpo.
	  • Contador de balas: com uma arma de pente na mão (Pistola), um quadrinho no meio de baixo, acima da barra de
	    ferramentas, mostra o atributo Ammo da ferramenta (o servidor conta) ou "RECARREGANDO...".
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local player = Players.LocalPlayer
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local Locale = require(Shared:WaitForChild("Locale"))
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local UI = require(script.Parent:WaitForChild("UIKit"))

local AttackInput = {}

local AIM_REACH = 500 -- até onde a mira procura uma superfície (o servidor corta no alcance da arma)

local lastSent: { [string]: number } = {} -- só para dar "sensação" de intervalo; quem manda é o servidor
local hooked: { [Instance]: boolean } = setmetatable({}, { __mode = "k" }) :: any
local swinging: { [Instance]: boolean } = setmetatable({}, { __mode = "k" }) :: any
local tracks: { [string]: AnimationTrack } = {}
local tracksAnimator: Animator? = nil

local touchOnly = UserInputService.TouchEnabled and not UserInputService.MouseEnabled

---------------------------------------------------------------------
-- Estado do personagem
---------------------------------------------------------------------
local function rootOf(): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		return root
	end
	return nil
end

local function canAttackNow(): boolean
	local character = player.Character
	if not character or not rootOf() then
		return false
	end
	return character:GetAttribute("Knocked") ~= true and (tonumber(character:GetAttribute("Carrying")) or 0) <= 0
end

local function equippedTool(): Tool?
	local character = player.Character
	local tool = character and character:FindFirstChildOfClass("Tool")
	if tool and type(tool:GetAttribute("WeaponId")) == "string" then
		return tool
	end
	return nil
end

---------------------------------------------------------------------
-- Mira
---------------------------------------------------------------------
local function aimPoint(): Vector3?
	local camera = workspace.CurrentCamera
	if not camera then
		return nil
	end
	local origin: Vector3
	local direction: Vector3
	if touchOnly then
		origin = camera.CFrame.Position
		direction = camera.CFrame.LookVector
	else
		local at = UserInputService:GetMouseLocation()
		local ray = camera:ViewportPointToRay(at.X, at.Y)
		origin = ray.Origin
		direction = ray.Direction
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { player.Character :: Instance? }
	local result = workspace:Raycast(origin, direction * AIM_REACH, params)
	return if result then result.Position else origin + direction * AIM_REACH
end

---------------------------------------------------------------------
-- Balanço visual
---------------------------------------------------------------------
-- toca a animação do Config.Animations[name] se tiver ID; devolve true se tocou
local function playAnimation(name: string): boolean
	local id = Config.Animations[name]
	if type(id) ~= "string" or id == "" then
		return false
	end
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local animator = humanoid and humanoid:FindFirstChildOfClass("Animator")
	if not animator then
		return false
	end
	if animator ~= tracksAnimator then
		table.clear(tracks)
		tracksAnimator = animator
	end
	local track = tracks[name]
	if not track then
		local animation = Instance.new("Animation")
		animation.AnimationId = id
		track = animator:LoadAnimation(animation)
		tracks[name] = track
	end
	track:Play()
	return true
end

local function animationFor(weaponId: string): string
	local def = Config.Weapons[weaponId]
	if weaponId == "Soco" then
		return "Punch"
	elseif weaponId == "Chinelo" then
		return "Throw"
	elseif def and def.Kind == "Ranged" then
		return "Shoot"
	end
	return "Melee"
end

local function tweenBack(object: Instance, property: string, from: any, to: any)
	local half = Config.Combat.SwingTime
	local out = TweenService:Create(object, TweenInfo.new(half, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { [property] = to })
	out.Completed:Connect(function()
		if object.Parent then
			local back = TweenService:Create(object, TweenInfo.new(half * 1.5, Enum.EasingStyle.Quad, Enum.EasingDirection.InOut), { [property] = from })
			back.Completed:Connect(function()
				swinging[object] = nil
			end)
			back:Play()
		else
			swinging[object] = nil
		end
	end)
	out:Play()
end

local function shoulderOf(character: Model): Motor6D?
	local joint = character:FindFirstChild("RightShoulder", true) or character:FindFirstChild("Right Shoulder", true)
	if joint and joint:IsA("Motor6D") then
		return joint
	end
	return nil
end

local function swing(weaponId: string, tool: Tool?)
	if playAnimation(animationFor(weaponId)) then
		return
	end
	local angle = math.rad(Config.Combat.SwingAngle)
	local def = Config.Weapons[weaponId]
	if tool then
		if swinging[tool] then
			return
		end
		swinging[tool] = true
		local grip = tool.Grip
		local pose = if def and def.Kind == "Ranged" and weaponId ~= "Chinelo" then grip * CFrame.new(0, 0, 0.5) else grip * CFrame.Angles(-angle, 0, 0)
		tweenBack(tool, "Grip", grip, pose)
		return
	end
	local character = player.Character
	local joint = character and shoulderOf(character)
	if joint and not swinging[joint] then
		swinging[joint] = true
		local c0 = joint.C0
		tweenBack(joint, "C0", c0, c0 * CFrame.Angles(angle, 0, 0))
	end
end

---------------------------------------------------------------------
-- Pedir o ataque
---------------------------------------------------------------------
local function attack(tool: Tool?)
	if not canAttackNow() then
		return
	end
	local weaponId = if tool then tool:GetAttribute("WeaponId") else "Soco"
	local def = if type(weaponId) == "string" then Config.Weapons[weaponId] else nil
	if not def then
		return
	end
	local now = os.clock()
	if now - (lastSent[weaponId] or 0) < def.Cooldown then
		return
	end
	lastSent[weaponId] = now
	swing(weaponId, tool)
	Remotes:WaitForChild("Attack"):FireServer(weaponId, aimPoint())
end

local function hookTool(tool: Instance)
	if not tool:IsA("Tool") or hooked[tool] then
		return
	end
	local weaponId = tool:GetAttribute("WeaponId")
	if type(weaponId) ~= "string" then
		return
	end
	hooked[tool] = true
	tool.ToolTip = Locale.T("WEAPON_" .. weaponId)
	if not touchOnly then
		tool.Activated:Connect(function()
			attack(tool)
		end)
	end
end

local function watch(container: Instance)
	for _, child in container:GetChildren() do
		hookTool(child)
	end
	container.ChildAdded:Connect(hookTool)
end

local function onCharacter(character: Model)
	watch(character)
	local backpack = player:WaitForChild("Backpack", 10)
	if backpack then
		watch(backpack)
	end
end

---------------------------------------------------------------------
-- Contador de balas (atributo Ammo da ferramenta na mão; quem conta é o servidor)
---------------------------------------------------------------------
local function buildAmmo(gui: ScreenGui)
	local A = Config.UI.Ammo
	local C = UI.Colors
	local chip = UI.create("Frame", {
		Name = "Ammo",
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -A.Bottom),
		Size = UDim2.fromOffset(A.W, A.H),
		BackgroundColor3 = C.Panel,
		Visible = false,
		Parent = gui,
	}, { UI.corner(10), UI.border(C.Dark, 3) })
	UI.autoScale(chip)
	local label = UI.label({
		Name = "Count",
		Size = UDim2.new(1, -16, 1, -8),
		Position = UDim2.fromOffset(8, 4),
		Text = "",
		StrokeThickness = 1.5,
		Parent = chip,
	})
	local toolConn: RBXScriptConnection? = nil
	local function refresh()
		local tool = equippedTool()
		local ammo = if tool then tool:GetAttribute("Ammo") else nil
		local def = if tool then Config.Weapons[tool:GetAttribute("WeaponId")] else nil
		if type(ammo) ~= "number" or not (def and def.Magazine) then
			chip.Visible = false
			return
		end
		chip.Visible = true
		if ammo <= 0 then
			label.Text = Locale.T("RELOADING")
			label.TextColor3 = C.Orange
		else
			label.Text = Locale.T("AMMO", { ammo = math.floor(ammo), max = def.Magazine })
			label.TextColor3 = C.White
		end
	end
	local function watchTool()
		if toolConn then
			toolConn:Disconnect()
			toolConn = nil
		end
		local tool = equippedTool()
		if tool then
			toolConn = tool:GetAttributeChangedSignal("Ammo"):Connect(refresh)
		end
		refresh()
	end
	local function watchHands(character: Model)
		character.ChildAdded:Connect(watchTool)
		character.ChildRemoved:Connect(watchTool)
		watchTool()
	end
	player.CharacterAdded:Connect(watchHands)
	if player.Character then
		watchHands(player.Character)
	end
end

---------------------------------------------------------------------
-- Início
---------------------------------------------------------------------
function AttackInput.Start(gui: ScreenGui)
	player.CharacterAdded:Connect(onCharacter)
	if player.Character then
		task.spawn(onCharacter, player.Character)
	end

	-- PC: clique esquerdo sem ferramenta = Soco (com ferramenta, quem manda é o Activated dela)
	UserInputService.InputBegan:Connect(function(input: InputObject, processed: boolean)
		if processed or touchOnly or input.UserInputType ~= Enum.UserInputType.MouseButton1 then
			return
		end
		if not equippedTool() then
			attack(nil)
		end
	end)

	-- celular: botão ATACAR
	if UserInputService.TouchEnabled then
		local A = Config.UI.Attack
		local button = UI.button({
			Name = "AttackButton",
			AnchorPoint = Vector2.new(1, 1),
			Position = UDim2.new(1, -A.RightInset, 1, -A.BottomInset),
			Size = UDim2.fromOffset(A.W, A.H),
			BackgroundColor3 = UI.Colors.Red,
			Parent = gui,
		}, Locale.T("ATTACK_BUTTON"), function()
			attack(equippedTool())
		end)
		button:SetAttribute("PressSound", "") -- quem faz barulho é o golpe
		UI.autoScale(button, A.ScaleMul)
		local function refresh()
			local character = player.Character
			button.Visible = canAttackNow() and character ~= nil
		end
		local function watchCharacter(character: Model)
			character:GetAttributeChangedSignal("Knocked"):Connect(refresh)
			character:GetAttributeChangedSignal("Carrying"):Connect(refresh)
			refresh()
		end
		player.CharacterAdded:Connect(watchCharacter)
		if player.Character then
			watchCharacter(player.Character)
		end
	end

	local ammoOk, ammoErr = pcall(buildAmmo, gui)
	if not ammoOk then
		warn("[AttackInput] contador de balas falhou:", ammoErr)
	end

	Remotes:WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
		if kind == "Knockback" and type(data) == "table" and typeof(data.velocity) == "Vector3" then
			local root = rootOf()
			local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
			if root and not root.Anchored then
				if humanoid then
					humanoid:ChangeState(Enum.HumanoidStateType.Freefall)
				end
				root.AssemblyLinearVelocity = data.velocity
			end
		elseif kind == "Launch" then
			-- trampolim: a velocidade para cima, mantendo o andar (X e Z); o som e a cambalhota vêm pelo Effect
			local speed = Formulas.LaunchSpeed(data, workspace.Gravity)
			local root = rootOf()
			local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
			if speed and root and not root.Anchored then
				if humanoid then
					humanoid:ChangeState(Enum.HumanoidStateType.Freefall)
				end
				local v = root.AssemblyLinearVelocity
				root.AssemblyLinearVelocity = Vector3.new(v.X, speed, v.Z)
			end
		elseif kind == "Knocked" then
			playAnimation("Dizzy")
		end
	end)
end

return AttackInput
