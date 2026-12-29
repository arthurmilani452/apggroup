--[[
	NameTag (servidor): o nome diferente em cima da cabeça. O selo DONO (só do dono do jogo: quem decide é o Game/Admin) ou o dourado do VIP
	(Game/Store); sem nenhum dos dois, a etiqueta comum do Roblox. A etiqueta comum não muda de cor, por isso ela sai e esta entra no lugar. Quem se
	esconde some com ela junto (o Escape desliga toda BillboardGui do corpo).
	  NameTag.Paint(player, character?)  arruma a etiqueta dele agora. Lê os atributos do jogador: OwnerSeal (o selo) e Vip
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Strings = require(ReplicatedStorage.Shared.Strings) :: any

local NameTag = {}

local V, T = Config.Store.Vip, require(ReplicatedStorage.Shared.AdminRules).Numbers.Tag
local SEAL = Config.UI.Kit.Tones.Lendario -- as cores da plaquinha, de cima para baixo
local WHITE = Color3.new(1, 1, 1)

local function ink(parent: Instance, thickness: number)
	local stroke = Instance.new("UIStroke")
	stroke.Thickness, stroke.Color, stroke.LineJoinMode = thickness, Color3.fromHex(Config.UI.Colors.Tinta), Enum.LineJoinMode.Round
	stroke.Parent = parent
end

local function down(parent: Instance, top: string, bottom: string) -- o dourado do alto para baixo, como nos títulos do jogo
	local shine = Instance.new("UIGradient")
	shine.Rotation, shine.Color = 90, ColorSequence.new(Color3.fromHex(top), Color3.fromHex(bottom))
	shine.Parent = parent
end

local function text(parent: Instance, name: string, at: UDim2, size: UDim2, words: string, font: Enum.Font): TextLabel
	local label = Instance.new("TextLabel")
	label.Name, label.BackgroundTransparency = name, 1
	label.Position, label.Size = at, size
	label.Font, label.TextScaled, label.Text, label.TextColor3 = font, true, words, WHITE
	ink(label, 2.5)
	label.Parent = parent
	return label
end

-- a plaquinha dourada: tudo quadro e contorno, sem imagem (ninguém espera nada carregar)
local function seal(gui: BillboardGui)
	local plate = Instance.new("Frame")
	plate.Name, plate.AnchorPoint, plate.BorderSizePixel, plate.BackgroundColor3 = "Seal", Vector2.new(0.5, 0), 0, WHITE
	plate.Position, plate.Size = UDim2.new(0.5, 0, 0, 3), UDim2.fromScale(0.42, 0.42)
	local round = Instance.new("UICorner")
	round.CornerRadius, round.Parent = UDim.new(0.4, 0), plate
	ink(plate, 3)
	down(plate, SEAL[1], SEAL[2])
	local word = text(plate, "Word", UDim2.fromScale(0.06, 0.15), UDim2.fromScale(0.88, 0.8), Strings.pt.ADM_SEAL, Enum.Font.LuckiestGuy) -- (essa letra nasce alta: desce um pouco)
	word:SetAttribute("TextKey", "ADM_SEAL") -- a tela de cada um põe na língua dela (WorldSigns)
	plate.Parent = gui
end

function NameTag.Paint(player: Player, body: Model?)
	local character = body or player.Character
	local function wanted(): string?
		return if player:GetAttribute("OwnerSeal") == true then "Owner" elseif player:GetAttribute("Vip") == true then "Vip" else nil
	end
	if not character or not wanted() and not character:FindFirstChild("NameTag") then
		return
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid") or character:WaitForChild("Humanoid", 10)
	local head = character:WaitForChild("Head", 10)
	if not humanoid or not humanoid:IsA("Humanoid") or not head or not head:IsA("BasePart") then
		return
	end
	local kind = wanted() -- (a espera pelo corpo pode ter mudado)
	local owner = kind == "Owner"
	local old = character:FindFirstChild("NameTag")
	if (if old then old:GetAttribute("Kind") else nil) == kind then
		return
	end
	if character:GetAttribute("Hidden") == true then -- escondido, a etiqueta nova entregaria o lugar: espera sair
		character:GetAttributeChangedSignal("Hidden"):Once(function()
			NameTag.Paint(player, character)
		end)
		return
	end
	if old then
		old:Destroy()
		humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.Viewer -- a etiqueta comum volta
	end
	if not kind then
		return
	end
	local gui = Instance.new("BillboardGui")
	gui.Name = "NameTag"
	gui:SetAttribute("Kind", kind)
	gui.Adornee = head
	gui.Size = if owner then UDim2.fromOffset(T.W, T.H) else UDim2.fromOffset(220, 46)
	gui.StudsOffsetWorldSpace = Vector3.new(0, if owner then T.Up else 1.9, 0)
	gui.MaxDistance = humanoid.NameDisplayDistance
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	if owner then
		seal(gui)
	else
		text(gui, "Tag", UDim2.fromScale(0, 0), UDim2.fromScale(1, 0.4), "VIP", Enum.Font.Bangers)
	end
	down(text(gui, "Name", UDim2.fromScale(0, if owner then 0.53 else 0.38), UDim2.fromScale(1, if owner then 0.45 else 0.62), player.DisplayName, Enum.Font.FredokaOne), V.Light, V.Gold)
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	gui.Parent = character
end

return NameTag
