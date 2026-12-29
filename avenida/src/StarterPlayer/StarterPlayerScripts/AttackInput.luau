--[[
	AttackInput (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Pede o ataque ao servidor e mostra o golpe. A tela só pede ("ataquei, mirei aqui"); o servidor decide.
	  • PC: clique esquerdo (que a interface não usou). Com arma na mão, o Activated da ferramenta; sem ferramenta, Soco.
	  • Celular: o botão redondo de atacar, em cima do de pulo, com o desenho da arma que está na mão; mira no centro da câmera.
	  • O golpe é do WeaponFX (AttackInput.Strike, que o ClientMain põe aqui): o de cada arma, na hora do clique. Sem ele, o clipe
	    simples do BodyAnim. As outras telas recebem o efeito "Swing" do servidor, um por ataque aceito (FX).
	  • Evento "Knockback": o servidor manda o empurrão e a tela da vítima aplica na raiz do personagem. Se é esta tela que a prende no lugar (a cena de
	    um roubo, as mãos num botão), o AttackInput.Shoved solta antes; a âncora do servidor (o nocaute) fica.
	  • Evento "Launch": o trampolim (o servidor conferiu quem, onde e o intervalo) manda a velocidade para cima e a tela de
	    quem pulou a põe na raiz (Formulas.LaunchSpeed confere a mensagem), do mesmo jeito: o cliente é dono do corpo.
	  • Trocar de arma, as balas e a espera de cada golpe aparecem na WeaponBar.
]]

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local player = Players.LocalPlayer
local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local CombatRules = require(Shared:WaitForChild("CombatRules"))
local Config = require(Shared:WaitForChild("Config"))
local Formulas = require(Shared:WaitForChild("Formulas"))
local HudLayout = require(Shared:WaitForChild("HudLayout"))
local Locale = require(Shared:WaitForChild("Locale"))
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local ArmPhoto = require(script.Parent:WaitForChild("ArmPhoto"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local Hud = require(script.Parent:WaitForChild("Hud"))
local Skin = require(script.Parent:WaitForChild("Skin"))
local Toy = require(script.Parent:WaitForChild("Toy"))
local UI = require(script.Parent:WaitForChild("UIKit"))
local WeaponBar = require(script.Parent:WaitForChild("WeaponBar"))

local AttackInput = {}
AttackInput.Strike = nil :: ((Model, string) -> boolean)? -- o golpe da arma na tela (WeaponFX.Strike); false = não deu
AttackInput.Shoved = nil :: (() -> ())? -- o corpo vai voar: solta o que esta tela prendeu (RobberyFX.Shove, que o ClientMain põe aqui)

local AIM_PASS = 12 -- quantas peças que não seguram tiro a mira atravessa
local AIM_REACH = 500 -- até onde a mira procura uma superfície (o servidor corta no alcance da arma)

local lastSent: { [string]: number } = {} -- só para dar "sensação" de intervalo; quem manda é o servidor
local hooked: { [Instance]: boolean } = setmetatable({}, { __mode = "k" }) :: any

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
	return character:GetAttribute("Knocked") ~= true and (tonumber(character:GetAttribute("Carrying")) or 0) <= 0 and player:GetAttribute("Racing") ~= true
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
	-- o que não segura tiro (a parede invisível em cima do muro, a grade) não segura a mira; e o que está entre a câmera e quem atira também não, a não
	-- ser gente: com a câmera do lado de fora do muro, o tiro saía para trás
	local root = rootOf()
	local depth = if root then (root.Position - origin):Dot(direction) else 0
	for _ = 1, AIM_PASS do
		local result = workspace:Raycast(origin, direction * AIM_REACH, params)
		if not result then
			break
		end
		local part = result.Instance
		local behind = (result.Position - origin):Dot(direction) < depth and not CombatRules.Body(part)
		if not behind and not CombatRules.Passes(part) then
			return result.Position
		end
		params:AddToFilter(part)
	end
	return origin + direction * AIM_REACH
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
	if not CombatRules.Ready(lastSent, weaponId, now, 1, CombatRules.Star(player.Character, weaponId)) then -- a mesma conta do servidor: a espera da arma, e a de quem acabou de bater com outra
		return
	end
	lastSent[weaponId] = now
	local ok, done = false, false
	if AttackInput.Strike then
		ok, done = pcall(AttackInput.Strike, player.Character :: Model, weaponId)
	end
	if not (ok and done) then
		BodyAnim.Play(player.Character :: Model, BodyClips.ForWeapon(weaponId, def.Kind))
	end
	Remotes:WaitForChild("Attack"):FireServer(weaponId, aimPoint())
	WeaponBar.Struck(weaponId)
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
-- O botão de atacar do celular: o mesmo botão redondo dos lugares, com a arma da mão saltando para fora
---------------------------------------------------------------------
local function buildButton(gui: ScreenGui): TextButton
	local A = Config.UI.Attack
	local C = UI.Colors
	local button, text = UI.bare({
		Name = "AttackButton", AnchorPoint = Vector2.new(0.5, 0.5), Size = UDim2.fromOffset(A.Size, A.Size), Parent = gui,
	}, Locale.T("ATTACK_BUTTON"), function()
		attack(equippedTool())
	end)
	button:SetAttribute("PressSound", "") -- quem faz barulho é o golpe
	local function layer(name: string, image: string, size: number, z: number, tint: Color3?): ImageLabel
		return Toy.Image(button, name, image, {
			AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(size, size), ZIndex = z, ImageColor3 = if tint then Skin.Tint(tint) else C.White,
		})
	end
	layer("Case", "toy_botao", 1.1, 1)
	layer("Dome", "toy_miolo", 1.36, 2, C.Red)
	local icon = layer("Icon", "soco", A.Icon, 3)
	icon.ScaleType, icon.Rotation = Enum.ScaleType.Fit, -8
	text.AnchorPoint, text.Position, text.Size, text.ZIndex = Vector2.new(0.5, 1), UDim2.new(0.5, 0, 1, 5), UDim2.new(1, 8, 0, A.NameH), 4;
	(text:FindFirstChildOfClass("UIStroke") :: UIStroke).Thickness = 3
	WeaponBar.OnChange(function(weaponId, look, star)
		ArmPhoto.Set(icon, weaponId, star, look)
		UI.pulse(icon, 0.25)
	end)
	local function place()
		local at = HudLayout.Attack(Hud.Screen())
		button.Position = UDim2.fromOffset(at.X + at.W / 2, at.Y + at.H / 2)
		UI.autoScale(button, at.W / (A.Size * UI.currentScale()))
	end
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(place)
	place()
	return button
end

---------------------------------------------------------------------
-- Início
---------------------------------------------------------------------
function AttackInput.Start(gui: ScreenGui)
	player.CharacterAdded:Connect(onCharacter)
	if player.Character then
		task.spawn(onCharacter, player.Character)
	end

	-- PC e console: clique esquerdo ou gatilho da direita sem ferramenta = Soco (com ferramenta, quem manda é o Activated dela)
	UserInputService.InputBegan:Connect(function(input: InputObject, processed: boolean)
		local pad = input.KeyCode == Enum.KeyCode.ButtonR2 and GuiService.SelectedObject == nil -- no controle, o gatilho da direita (com ferramenta, o Roblox mesmo a usa)
		if processed or (touchOnly and not pad) or not (pad or input.UserInputType == Enum.UserInputType.MouseButton1) then
			return
		end
		if not equippedTool() then
			attack(nil)
		end
	end)

	if UserInputService.TouchEnabled then
		local button = buildButton(gui)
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
		player:GetAttributeChangedSignal("Racing"):Connect(refresh) -- na corrida ninguém bate em ninguém
	end

	local function letGo()
		if AttackInput.Shoved then
			AttackInput.Shoved()
		end
	end
	Remotes:WaitForChild("Event").OnClientEvent:Connect(function(kind: any, data: any)
		if kind == "Knockback" and type(data) == "table" and typeof(data.velocity) == "Vector3" then
			letGo()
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
			if speed then
				letGo()
			end
			local root = rootOf()
			local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
			if speed and root and not root.Anchored then
				if humanoid then
					humanoid:ChangeState(Enum.HumanoidStateType.Freefall)
				end
				local v = root.AssemblyLinearVelocity
				root.AssemblyLinearVelocity = Vector3.new(v.X, speed, v.Z)
			end
		end
	end)
end

return AttackInput
