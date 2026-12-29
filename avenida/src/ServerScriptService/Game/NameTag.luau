--[[
	NameTag (servidor): o nome em cima da cabeça, com o cargo em cima dele: o selo DONO (só do dono do jogo: quem decide é o Game/Admin), o selo VIP
	(Game/Store) ou só o nome, branco. A etiqueta comum do Roblox sai, porque ela não muda de cor nem desvia da coroa. O pé da etiqueta encosta no topo
	do que há na cabeça (SizeOffset), então de perto e de longe ela nunca entra no cabelo; cada tela sobe mais para a coroa da avenida (NameLift).
	Quem se esconde some com ela junto (o Escape desliga toda BillboardGui do corpo). Quem só tem o nome não vê o próprio, como no Roblox (NameLift).
	  NameTag.Paint(player, character?)  arruma a etiqueta dele agora. Lê os atributos do jogador: OwnerSeal (o selo) e Vip
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local HeadTop = require(ReplicatedStorage.Shared.HeadTop)
local Strings = require(ReplicatedStorage.Shared.Strings) :: any

local NameTag = {}

local V, T = Config.Store.Vip, require(ReplicatedStorage.Shared.AdminRules).Numbers.Tag
local SEALS: { [string]: { string } } = { Owner = Config.UI.Kit.Tones.Lendario, Vip = Config.UI.Kit.Tones.Epico } -- as cores da plaquinha, de cima para baixo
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

-- a plaquinha do cargo: tudo quadro e contorno, sem imagem (ninguém espera nada carregar)
local function seal(box: Frame, kind: string)
	local plate = Instance.new("Frame")
	plate.Name, plate.AnchorPoint, plate.BorderSizePixel, plate.BackgroundColor3 = "Seal", Vector2.new(0.5, 0), 0, WHITE
	plate.Position, plate.Size = UDim2.new(0.5, 0, 0, 3), UDim2.fromScale(0.42, 0.42)
	local round = Instance.new("UICorner")
	round.CornerRadius, round.Parent = UDim.new(0.4, 0), plate
	ink(plate, 3)
	down(plate, SEALS[kind][1], SEALS[kind][2])
	local word = text(plate, "Word", UDim2.fromScale(0.06, 0.15), UDim2.fromScale(0.88, 0.8), if kind == "Owner" then Strings.pt.ADM_SEAL else "VIP", Enum.Font.LuckiestGuy) -- (essa letra nasce alta: desce um pouco)
	if kind == "Owner" then
		word:SetAttribute("TextKey", "ADM_SEAL") -- a tela de cada um põe na língua dela (WorldSigns)
	end
	plate.Parent = box
end

function NameTag.Paint(player: Player, body: Model?)
	local character = body or player.Character
	if not character then
		return
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid") or character:WaitForChild("Humanoid", 10)
	local head = character:WaitForChild("Head", 10)
	if not humanoid or not humanoid:IsA("Humanoid") or not head or not head:IsA("BasePart") then
		return
	end
	local kind = if player:GetAttribute("OwnerSeal") == true then "Owner" elseif player:GetAttribute("Vip") == true then "Vip" else "Plain" -- (depois da espera pelo corpo)
	local old = character:FindFirstChild("NameTag")
	if old and old:GetAttribute("Kind") == kind then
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
	end
	local plain = kind == "Plain"
	local gui = Instance.new("BillboardGui")
	gui.Name = "NameTag"
	gui:SetAttribute("Kind", kind)
	gui.Adornee = head
	local high, far = if plain then T.Plain else T.H, (1 - T.Keep) / T.Stud -- far = a parte que encolhe com a distância, em studs
	gui.Size = UDim2.new(T.W * far, T.W * T.Keep, high * far, high * T.Keep)
	gui.SizeOffset = Vector2.new(0, 0.5) -- o pé da etiqueta é que fica na altura, e não o meio: de perto o meio cairia na cabeça
	gui.StudsOffsetWorldSpace = Vector3.new(0, HeadTop.Of(character, head, T.Tall) + T.Air, 0)
	gui.MaxDistance = humanoid.NameDisplayDistance
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	local box = Instance.new("Frame") -- cresce de perto só até o tamanho dela, com o pé no mesmo lugar
	box.Name, box.BackgroundTransparency, box.AnchorPoint = "Box", 1, Vector2.new(0.5, 1)
	box.Position, box.Size = UDim2.fromScale(0.5, 1), UDim2.fromScale(1, 1)
	local most = Instance.new("UISizeConstraint")
	most.MaxSize, most.Parent = Vector2.new(T.W, high), box
	box.Parent = gui
	if not plain then
		seal(box, kind)
	end
	local name = text(box, "Name", UDim2.fromScale(0, if plain then 0 else 0.53), UDim2.fromScale(1, if plain then 1 else 0.45), player.DisplayName, Enum.Font.FredokaOne)
	if not plain then
		down(name, V.Light, V.Gold)
	end
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	gui.Parent = character
	-- o Roblox troca a cabeça quando o visual acaba de carregar; presa na velha, a etiqueta cairia para o meio do corpo
	character.ChildAdded:Connect(function(child)
		if child.Name == "Head" and child:IsA("BasePart") and gui.Parent == character then
			gui.Adornee = child
		end
	end)
end

return NameTag
