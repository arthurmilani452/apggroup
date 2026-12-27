--[[
	StaffDoor (ModuleScript em StarterPlayer > StarterPlayerScripts): a porta da sala das câmeras (o modelo PortaReforco, na parede do fundo da loja de eletrônicos).
	A câmera viu alguém: o servidor põe o reforço em frente a ela e avisa (Remotes.Effect "BackDoor"); aqui a folha escancara de supetão, bate, a luz de cima gira
	vermelha e, depois que ele passou, ela fecha com um tranco. Na volta dele (out) ela abre devagar, sem luz. Quem atravessa o vão é o desenho do segurança
	(GuardLife); o escuro lá de dentro é uma chapa do próprio modelo. Puro enfeite: nada disto colide.
	  StaffDoor.Open(parte, out)   parte = a BackDoor da loja
	  StaffDoor.Angle(t, out)      de 0 (fechada) a 1 (aberta; passa um pouco), t segundos depois do aviso
]]

local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"))
local FX = require(script.Parent:WaitForChild("FX"))
local Juice = require(script.Parent:WaitForChild("Juice"))
local SceneKit = require(script.Parent:WaitForChild("SceneKit"))

local StaffDoor = {}

local D = Config.StaffDoor

type Door = {
	Leaf: any, Rest: CFrame, Hinge: CFrame, Lamps: { { Part: BasePart, Color: Color3, Material: Enum.Material } }, Glow: PointLight?, -- a folha, onde ela fecha, o eixo
	At: number, Out: boolean, Rang: boolean,
}

local doors: { [Instance]: Door } = {}
local link: RBXScriptConnection? = nil

local function smooth(x: number): number
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

function StaffDoor.Angle(t: number, out: boolean?): number
	local open, hold = if out then D.Slow else D.Fast, if out then D.HoldOut else D.Hold
	if t <= 0 then
		return 0
	elseif t < open then
		return if out then smooth(t / open) else math.sin(t / open * math.pi / 2)
	elseif t < hold then -- bateu na parede: treme e assenta
		local s = t - open
		return if out then 1 else 1 - 0.13 * math.exp(-7 * s) * math.abs(math.sin(s * 15))
	elseif t < hold + D.Close then
		return 1 - ((t - hold) / D.Close) ^ 2
	end
	local s = t - hold - D.Close
	return if s < D.Settle then 0.05 * math.exp(-9 * s) * math.abs(math.sin(s * 19)) else 0
end

local function lamps(door: Door, on: boolean)
	for _, lamp in door.Lamps do
		lamp.Part.Material = if on then Enum.Material.Neon else lamp.Material
		lamp.Part.Color = if on then lamp.Color:Lerp(Color3.new(1, 1, 1), 0.25) else lamp.Color
	end
	if door.Glow then
		door.Glow.Enabled = on
	end
end

local function put(door: Door, angle: number)
	door.Leaf:PivotTo(door.Hinge * CFrame.Angles(0, -math.rad(D.Turn) * angle, 0) * door.Hinge:Inverse() * door.Rest)
end

local function step()
	local now = os.clock()
	for home, door in doors do
		local t = now - door.At
		local whole = (if door.Out then D.HoldOut else D.Hold) + D.Close + D.Settle
		if not home:IsDescendantOf(Workspace) or t >= math.max(whole, if door.Out then 0 else D.Light) then
			put(door, 0)
			lamps(door, false)
			doors[home] = nil
			continue
		end
		put(door, StaffDoor.Angle(t, door.Out))
		if not door.Out then
			lamps(door, t < D.Light and (SceneKit.Still() or t * D.Blink % 1 < 0.6))
		end
		local shut = (if door.Out then D.HoldOut else D.Hold) + D.Close
		if not door.Rang and t >= shut then
			door.Rang = true
			FX.Sound(D.Bang.Sound, door.Hinge.Position, D.Bang.Shut[1], D.Bang.Shut[2]) -- o tranco de quando fecha
		end
	end
	if next(doors) == nil and link then
		link:Disconnect()
		link = nil
	end
end

-- a porta desta loja, a folha e o eixo dela, no quadro do modelo (a frente em -Z, a dobradiça do lado +X): a folha é o Model que o Swaps junta, com o pivô na
-- dobradiça, ou a peça Folha da versão em blocos (o eixo é a borda dela, e quem diz para onde a porta olha é a Anchor)
local function find(shop: Instance): (Instance?, any, CFrame?)
	local home = shop:FindFirstChild("PortaReforco")
	local leaf: any = home and home:FindFirstChild("Folha", true)
	local anchor = home and home:FindFirstChild("Anchor")
	if leaf and leaf:IsA("Model") then
		return home, leaf, leaf:GetPivot()
	elseif leaf and leaf:IsA("BasePart") and anchor and anchor:IsA("BasePart") then
		return home, leaf, CFrame.new(leaf.Position - Vector3.new(0, leaf.Size.Y / 2, 0)) * anchor.CFrame.Rotation * CFrame.new(leaf.Size.X / 2, 0, 0)
	end
	return nil, nil, nil
end

function StaffDoor.Open(part: Instance?, out: boolean)
	local shop = part and part.Parent
	local camera = Workspace.CurrentCamera
	if not shop then
		return
	end
	local home, leaf, hinge = find(shop)
	if not (home and hinge and camera) or (camera.CFrame.Position - hinge.Position).Magnitude > D.Far then
		return
	end
	if not out then
		FX.Sound(D.Bang.Sound, hinge.Position, D.Bang.Open[1], D.Bang.Open[2])
		FX.Puff(hinge * CFrame.new(-D.Half, 1, -1), D.Dust)
		local _, root = SceneKit.Body()
		if root and (root.Position - hinge.Position).Magnitude < Config.FX.ShakeRange and not SceneKit.Still() then
			Juice.Shake(D.Shake, 0.2)
		end
	end
	local door = doors[home]
	if door then -- já estava aberta para outro: continua do ponto em que está
		local angle = math.clamp(StaffDoor.Angle(os.clock() - door.At, door.Out), 0, 1)
		door.Out, door.Rang = out and door.Out, false
		door.At = os.clock() - (if door.Out then D.Slow * angle else D.Fast * math.asin(angle) * 2 / math.pi)
		return
	end
	local list = {}
	for _, d in home:GetDescendants() do
		if d:IsA("BasePart") and string.sub(d.Name, 1, 3) == "Luz" then
			table.insert(list, { Part = d, Color = d.Color, Material = d.Material })
		end
	end
	local glow: PointLight? = nil
	if list[1] and not SceneKit.Low() then
		glow = list[1].Part:FindFirstChildOfClass("PointLight")
		if not glow then
			local new = Instance.new("PointLight")
			new.Color, new.Range, new.Brightness, new.Enabled = Color3.fromRGB(255, 60, 70), 18, 3, false
			new.Parent = list[1].Part
			glow = new
		end
	end
	doors[home] = { Leaf = leaf, Rest = leaf:GetPivot(), Hinge = hinge, Lamps = list, Glow = glow, At = os.clock(), Out = out, Rang = false }
	if not link then
		link = RunService.PreRender:Connect(step)
	end
end

return StaffDoor
