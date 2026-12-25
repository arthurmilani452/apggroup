--[[
	GangMarks (ModuleScript em StarterPlayer > StarterPlayerScripts)
	A marca da quadrilha no mundo, só na tela de cada um (os dados são do servidor: os atributos Gang e GangLook de cada pessoa e o Crown de
	ReplicatedStorage.Ranking, a campeã da semana passada, que ganha a coroa):
	  • um remendo redondo costurado no malote de quem é do bando. Quem leva um item inteiro nas costas, sem saco, leva o remendo pendurado nele;
	  • uma bandeira no pilar do portão da base, com o pano ao vento (sem cerca, ela fica fincada no mesmo lugar). Com a peça BandeiraQuadrilha
	    (o pano dela é a parte Pano) é ela que aparece; sem ela, a montada aqui;
	  • o emblema ao lado do nome, na placa em cima da base.
	Também avisa o PromptFilter quando alguém entra no meu bando ou sai dele: o "INVADIR" some na base de quem é de dentro.
	Longe, com gráficos baixos ou com "menos movimento", o pano fica parado.
	  GangMarks.Start()
	  GangMarks.Scan()                      - confere todas as bases agora
	  GangMarks.Step(dt)                    - um quadro do vento
	  GangMarks.Dress(malote, look, coroa?) - costura o remendo; look = nil tira
	  GangMarks.Find(id)                    - quem é esta pessoa (a conferência ao vivo põe a dela aqui)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TextService = game:GetService("TextService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Rules = require(Shared:WaitForChild("GangRules"))
local FX = require(script.Parent:WaitForChild("FX"))
local GangBadge = require(script.Parent:WaitForChild("GangBadge"))
local PromptFilter = require(script.Parent:WaitForChild("PromptFilter"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local GangMarks = {}

local F = Config.Gang.Flag
local player = Players.LocalPlayer -- nil só na conferência ao vivo

local FELT, THREAD, WOOD, GOLD, STONE = { 255, 244, 222 }, Color3.fromHex("#9A6A34"), { 185, 119, 63 }, { 255, 200, 61 }, { 142, 146, 164 }
local STITCHES = 14

function GangMarks.Find(id: number): Instance?
	return Players:GetPlayerByUserId(id)
end

local function crownOf(): string
	local folder = ReplicatedStorage:FindFirstChild("Ranking")
	return tostring(folder and folder:GetAttribute("Crown") or "")
end

-- a cara do bando de alguém, se é a campeã, e um texto que muda quando qualquer um dos dois muda
local function markOf(who: Instance?): (any?, boolean, string)
	local id = who and who:GetAttribute("Gang")
	local look = who and Rules.Decode(who:GetAttribute("GangLook"))
	if type(id) ~= "string" or id == "" or not look then
		return nil, false, ""
	end
	local crown = id == crownOf()
	return look, crown, Rules.Encode(look) .. (if crown then "*" else "")
end

local function lowGfx(): boolean
	return player ~= nil and player:GetAttribute("LowGfx") == true
end

---------------------------------------------------------------------
-- O remendo: um disco de feltro com a costura na beirada e o emblema bordado
---------------------------------------------------------------------
local function embroider(part: BasePart, face: Enum.NormalId, look: any, crown: boolean, far: number, share: number)
	local gui = UI.create("SurfaceGui", {
		Name = "Badge", Face = face, SizingMode = Enum.SurfaceGuiSizingMode.FixedSize, CanvasSize = Vector2.new(220, 220), LightInfluence = 1, MaxDistance = far, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling, Parent = part,
	})
	for i = 1, if lowGfx() then 0 else STITCHES do
		local turn = i / STITCHES * 2 * math.pi
		UI.create("Frame", {
			Name = "Stitch", AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5 + math.cos(turn) * 0.455, 0.5 + math.sin(turn) * 0.455), Size = UDim2.fromScale(0.026, 0.1), Rotation = math.deg(turn), BackgroundColor3 = THREAD, BorderSizePixel = 0,
			Skin = false, Parent = gui,
		}, { UI.create("UICorner", { CornerRadius = UDim.new(0.5, 0) }) })
	end
	GangBadge.Draw(gui, look, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(share, share), ZIndex = 2 }, crown)
end

-- o disco nasce com o +X dele para fora (a frente) e o +Y para cima
local function patch(parent: Instance, wide: number, thick: number, look: any, crown: boolean, far: number, both: boolean?): Part
	local disc = FX.Block(parent, Vector3.new(thick, wide, wide), FELT, Enum.PartType.Cylinder)
	disc.Name = "GangPatch"
	embroider(disc, Enum.NormalId.Right, look, crown, far, 0.78)
	if both then
		embroider(disc, Enum.NormalId.Left, look, crown, far, 0.78)
	end
	return disc
end

local function outward(at: Vector3, normal: Vector3): CFrame
	local x = normal.Unit
	local y = (Vector3.yAxis - x * x.Y).Unit
	return CFrame.fromMatrix(at, x, y, x:Cross(y))
end

---------------------------------------------------------------------
-- No malote
---------------------------------------------------------------------
-- o saco desenhado (art/blender/Malote.py) no tamanho dele: 1,4 de largura, a parte mais gorda da barriga a 0,37 embaixo do meio da peça e, ali,
-- uma elipse de 0,7 por 0,45. O remendo fica ao lado do "$", virado para quem vem atrás
local BAG = { Wide = 1.4, Drop = -0.37, A = 0.7, B = 0.45, Turn = math.rad(52), Patch = 0.62, Thick = 0.16 }
local TAG = { Wide = 0.66, Thick = 0.14, Cord = 0.24 } -- pendurado num item

local function stick(part: BasePart, body: BasePart, at: CFrame)
	part.Anchored, part.Massless = false, true
	part.CFrame = body.CFrame * at
	local weld = Instance.new("Weld")
	weld.Name = "GangWeld"
	weld.Part0, weld.Part1, weld.C0 = body, part, at
	weld.Parent = part
end

-- o corpo do malote e o tronco em que ele está preso
local function bodyOf(bag: Instance): (BasePart?, BasePart?)
	local joint = bag:FindFirstChild("BagJoint", true)
	if joint and joint:IsA("Motor6D") then
		return joint.Part1, joint.Part0
	end
	return nil, nil
end

-- a caixa do item vista do tronco: quanto ele ocupa para baixo, e onde está o meio
local function hangOf(bag: Instance, torso: BasePart): (Vector3, number)
	local lowest, sum, back, count = math.huge, Vector3.zero, -math.huge, 0
	for _, d in bag:GetDescendants() do
		if d:IsA("BasePart") and d.Name ~= "GangPatch" and d.Name ~= "GangCord" then
			local cf, half = torso.CFrame:ToObjectSpace(d.CFrame), d.Size / 2
			local reach = math.abs(cf.XVector.Y) * half.X + math.abs(cf.YVector.Y) * half.Y + math.abs(cf.ZVector.Y) * half.Z
			lowest = math.min(lowest, cf.Y - reach)
			back = math.max(back, cf.Z)
			sum += cf.Position
			count += 1
		end
	end
	return if count > 0 then Vector3.new(sum.X / count, lowest, back) else Vector3.zero, count
end

function GangMarks.Dress(bag: Instance, look: any?, crown: boolean?)
	for _, name in { "GangPatch", "GangCord" } do
		local old = bag:FindFirstChild(name)
		if old then
			old:Destroy()
		end
	end
	local body, torso = bodyOf(bag)
	if not (look and body and torso) then
		return
	end
	if bag:GetAttribute("Load") == "Item" then
		local at, count = hangOf(bag, torso)
		if count == 0 then
			return
		end
		local rest = body.CFrame:ToObjectSpace(torso.CFrame) -- do tronco para a peça: o que balança o item leva o remendo junto
		local cord = FX.Block(bag, Vector3.new(TAG.Cord + 0.24, 0.07, 0.07), { 170, 116, 52 }, Enum.PartType.Cylinder)
		cord.Name = "GangCord"
		stick(cord, body, rest * CFrame.new(at - Vector3.new(0, TAG.Cord / 2 - 0.1, 0)) * CFrame.Angles(0, 0, math.pi / 2))
		local tag = patch(bag, TAG.Wide, TAG.Thick, look, crown == true, F.PatchFar, true)
		stick(tag, body, rest * outward(at - Vector3.new(0, TAG.Cord + TAG.Wide / 2 - 0.06, 0), Vector3.zAxis))
		return
	end
	local s = body.Size.X / BAG.Wide
	local x, z = BAG.A * math.sin(BAG.Turn), BAG.B * math.cos(BAG.Turn)
	local normal = Vector3.new(x / BAG.A ^ 2, 0, z / BAG.B ^ 2).Unit
	local sewn = patch(bag, BAG.Patch * s, BAG.Thick * s, look, crown == true, F.PatchFar)
	stick(sewn, body, outward(Vector3.new(x, BAG.Drop, z) * s - normal * 0.02 * s, normal))
end

---------------------------------------------------------------------
-- No portão
---------------------------------------------------------------------
type Flag = { key: string, folder: Instance, foot: CFrame, strips: { BasePart }, frames: { CFrame }, disc: BasePart?, pano: BasePart?, hinge: CFrame?, rest: CFrame?, seed: number }
local flags: { [Instance]: Flag } = {}
local clock = 0

local WIDE, TALL = F.Cloth[1], F.Cloth[2]
local STRIP = WIDE / F.Strips

-- o pano a `d` studs do mastro: o meio dele e para onde aponta
local function cloth(foot: CFrame, d: number, t: number): CFrame
	local far = d / WIDE
	local grip = math.min(1, far * 1.8) -- preso no mastro: a ponta balança mais
	local phase = d * F.Wave[2] - t * F.Wave[3]
	local lift = F.Wave[1] * grip * math.sin(phase)
	local slope = F.Wave[1] * grip * F.Wave[2] * math.cos(phase)
	local right = Vector3.new(1, 0, -slope).Unit
	return foot * CFrame.fromMatrix(Vector3.new(-d, F.Top - TALL / 2 - 0.16 * far * far, lift), right, Vector3.yAxis)
end

local function wave(flag: Flag, t: number)
	for i = 1, #flag.strips do
		flag.frames[i] = cloth(flag.foot, (i - 0.5) * STRIP, t)
	end
	Workspace:BulkMoveTo(flag.strips, flag.frames, Enum.BulkMoveMode.FireCFrameChanged)
	if flag.disc then
		-- o +X do disco é a frente dele: vira para a rua
		flag.disc.CFrame = cloth(flag.foot, WIDE / 2, t) * CFrame.Angles(0, -math.pi / 2, 0)
	end
	if flag.pano and flag.hinge and flag.rest then
		flag.pano.CFrame = flag.hinge * CFrame.Angles(0, math.rad(5) * math.sin(t * 1.4), 0) * flag.rest
	end
end

local function rod(parent: Instance, name: string, foot: CFrame, from: number, to: number, wide: number, color: { number }): Part
	local part = FX.Block(parent, Vector3.new(to - from, wide, wide), color, Enum.PartType.Cylinder)
	part.Name = name
	part.CFrame = foot * CFrame.new(0, (from + to) / 2, 0) * CFrame.Angles(0, 0, math.pi / 2)
	return part
end

-- a peça desenhada: o pano dela fica do tamanho e no lugar do nosso, e o emblema nas duas faces lisas
local function drawn(flag: Flag, look: any, crown: boolean): boolean
	local model = FX.Made("BandeiraQuadrilha")
	if not model then
		return false
	end
	local pano: BasePart? = nil
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and string.sub(d.Name, 1, 4) == "Pano" then
			pano = d
		end
	end
	if not pano then
		model:Destroy()
		return false
	end
	local flat = pano.Size.X >= pano.Size.Z -- o pano é fino no Z (ou no X)
	model:ScaleTo(model:GetScale() * WIDE / math.max(pano.Size.X, pano.Size.Z))
	local box, size = model:GetBoundingBox()
	local cloth0, mast = pano.Position, box.Position
	local side = if flat then cloth0.X - mast.X else cloth0.Z - mast.Z
	-- vira o pano para longe do portão (o -X da base) e põe o meio dele no lugar do nosso
	local turn = if flat then (if side > 0 then math.pi else 0) else (if side > 0 then -math.pi / 2 else math.pi / 2)
	local frame = flag.foot * CFrame.new(-WIDE / 2 - 0.1, F.Top - TALL / 2, 0) * CFrame.Angles(0, turn, 0)
	model:PivotTo(frame * CFrame.new(cloth0):ToObjectSpace(model:GetPivot()))
	model.Parent = flag.folder
	local bottom = flag.foot:PointToObjectSpace(model:GetBoundingBox().Position).Y - size.Y / 2
	if bottom > 0.5 then -- o mastro dela não chega ao chão
		rod(flag.folder, "Pole", flag.foot, -0.2, bottom + 0.3, 0.34, WOOD)
	end
	pano.Color = GangBadge.Color(look)
	for _, face in if flat then { Enum.NormalId.Front, Enum.NormalId.Back } else { Enum.NormalId.Left, Enum.NormalId.Right } do
		local across = math.max(pano.Size.X, pano.Size.Z)
		local gui = UI.create("SurfaceGui", {
			Name = "Badge", Face = face, SizingMode = Enum.SurfaceGuiSizingMode.FixedSize, CanvasSize = Vector2.new(math.round(260 * across / pano.Size.Y), 260), LightInfluence = 1, MaxDistance = F.Far, ResetOnSpawn = false, ZIndexBehavior = Enum.ZIndexBehavior.Sibling,
			Parent = pano,
		})
		GangBadge.Draw(gui, look, { AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.84, 0.84), SizeConstraint = Enum.SizeConstraint.RelativeYY }, crown)
	end
	flag.pano = pano
	flag.hinge = flag.foot * CFrame.new(0, F.Top - TALL / 2, 0)
	flag.rest = flag.hinge:ToObjectSpace(pano.CFrame)
	return true
end

local function buildFlag(plot: Instance, look: any, crown: boolean, key: string): Flag?
	local anchors = plot:FindFirstChild("Anchors")
	local gate = anchors and anchors:FindFirstChild("Gate")
	if not (anchors and anchors:IsA("BasePart") and gate and gate:IsA("Attachment")) then
		return nil
	end
	local built = plot:FindFirstChild("Built")
	local door = built and built:FindFirstChild("Gate")
	local level = tonumber(door and door:GetAttribute("Level")) or 0
	local post = if level >= 3 then 2.2 else 1 -- a grossura do pilar do portão (PlotBuilder)
	local tall = if Config.Fence[level] then Config.Fence[level].Height else 0
	local at = gate.Position
	local folder = Instance.new("Folder")
	folder.Name = "GangFlag" .. plot.Name
	local flag: Flag = {
		key = key, folder = folder, foot = anchors.CFrame * CFrame.new(at.X - (F.Gate / 2 + post / 2 + 0.1), 0, at.Z + post / 2 + 0.45), strips = {}, frames = {}, disc = nil, pano = nil, hinge = nil, rest = nil, seed = #plot.Name + at.X + anchors.Position.X * 0.13,
	}
	if not drawn(flag, look, crown) then
		rod(folder, "Pole", flag.foot, -0.2, F.Pole, 0.34, WOOD)
		local ball = FX.Block(folder, Vector3.one * 0.8, GOLD, Enum.PartType.Ball)
		ball.Name, ball.CFrame = "Ball", flag.foot * CFrame.new(0, F.Pole + 0.2, 0)
		for _ = 1, F.Strips do
			local strip = FX.Block(folder, Vector3.new(STRIP * 1.12, TALL, 0.12), WOOD)
			strip.Name, strip.Color = "Cloth", GangBadge.Color(look)
			table.insert(flag.strips, strip)
		end
		flag.disc = patch(folder, F.Badge, 0.42, look, crown, F.Far, true)
	end
	rod(folder, "Foot", flag.foot, -0.2, 0.42, 1.15, STONE)
	for _, y in if tall >= 6 then { 1.6, 5.4 } elseif tall > 0 then { 1, 2.6 } else {} do -- as argolas que prendem o mastro no pilar
		rod(folder, "Ring", flag.foot, y - 0.14, y + 0.14, 0.58, GOLD)
		local arm = FX.Block(folder, Vector3.new(0.2, 0.2, 0.6), GOLD)
		arm.Name, arm.CFrame = "Arm", flag.foot * CFrame.new(0, y, -0.35)
	end
	wave(flag, flag.seed)
	folder.Parent = FX.Folder()
	return flag
end

local function dropFlag(plot: Instance)
	local flag = flags[plot]
	if flag then
		flags[plot] = nil
		flag.folder:Destroy()
	end
end

---------------------------------------------------------------------
-- Na placa: o emblema encostado no nome, com os dois no meio
---------------------------------------------------------------------
local PLATE = Config.Signs.Plot.Name -- { largura, altura } da placa, em studs
local GAP = 0.3

local function plate(plot: Instance, look: any?, crown: boolean, key: string)
	local anchors = plot:FindFirstChild("Anchors")
	local gui = anchors and anchors:FindFirstChild("OwnerSign")
	local label = gui and gui:FindFirstChild("Text")
	if not (gui and label and label:IsA("TextLabel")) then
		return
	end
	local stamp = if look then key .. label.Text else ""
	if (gui:GetAttribute("GangMark") or "") == stamp then
		return
	end
	gui:SetAttribute("GangMark", stamp)
	local old = gui:FindFirstChild("GangBadge")
	if old then
		old:Destroy()
	end
	if not look then
		label.Position, label.Size = UDim2.fromScale(0, 0), UDim2.fromScale(1, 1)
		return
	end
	-- o nome fica na largura que sobra, e o emblema na frente dele: a letra é a maior que cabe, como o TextScaled faz
	local side = PLATE[2] * 1.12
	local room = PLATE[1] - side - GAP
	local text = TextService:GetTextSize(label.Text, 100, label.Font, Vector2.new(1e4, 1e3))
	local wide = math.min(room, text.X * PLATE[2] / math.max(1, text.Y) * 1.03)
	local left = (PLATE[1] - wide - side - GAP) / 2
	label.Position, label.Size = UDim2.fromScale((left + side + GAP) / PLATE[1], 0), UDim2.fromScale(wide / PLATE[1], 1)
	GangBadge.Draw(gui, look, { AnchorPoint = Vector2.new(0, 0.5), Position = UDim2.fromScale(left / PLATE[1], 0.46), Size = UDim2.fromScale(side / PLATE[1], side / PLATE[2]), ZIndex = 2 }, crown)
end

---------------------------------------------------------------------
-- Quem é de quem
---------------------------------------------------------------------
function GangMarks.Scan()
	local plots = Workspace:FindFirstChild("Plots")
	for plot in flags do
		if not plot:IsDescendantOf(Workspace) then
			dropFlag(plot)
		end
	end
	for _, plot in if plots then plots:GetChildren() else {} do
		local id = tonumber(plot:GetAttribute("Owner")) or 0
		local look, crown, key = markOf(if id > 0 then GangMarks.Find(id) else nil)
		plate(plot, look, crown, key)
		local built = plot:FindFirstChild("Built")
		local gate = built and built:FindFirstChild("Gate")
		local stamp = key .. "|" .. tostring(gate and gate:GetAttribute("Level"))
		local flag = flags[plot]
		if flag and (not look or flag.key ~= stamp) then
			dropFlag(plot)
			flag = nil
		end
		if look and built and not flag then
			flags[plot] = buildFlag(plot, look, crown, stamp)
		end
	end
end

local since = 0
function GangMarks.Step(dt: number)
	since += dt
	if since < 1 / 24 then
		return
	end
	clock += since
	since = 0
	local camera = Workspace.CurrentCamera
	if not camera or lowGfx() or UI.lessMotion() then
		return
	end
	for _, flag in flags do
		if (camera.CFrame.Position - flag.foot.Position).Magnitude < F.Move then
			wave(flag, clock + flag.seed)
		end
	end
end

local function watch(someone: Player)
	local links: { RBXScriptConnection } = {}
	local function sew(bag: Instance)
		if bag.Name ~= "MaloteBack" then
			return
		end
		task.spawn(function()
			for _ = 1, 40 do -- as peças do malote chegam aos poucos
				if bodyOf(bag) or not bag.Parent then
					break
				end
				task.wait(0.1)
			end
			local look, crown = markOf(someone)
			if bag.Parent then
				GangMarks.Dress(bag, look, crown)
			end
		end)
	end
	local function follow(character: Model)
		for _, link in links do
			link:Disconnect()
		end
		links = { character.ChildAdded:Connect(sew) }
		local bag = character:FindFirstChild("MaloteBack")
		if bag then
			sew(bag)
		end
	end
	local function change()
		if someone.Character then
			follow(someone.Character)
		end
		GangMarks.Scan()
	end
	someone.CharacterAdded:Connect(follow)
	someone:GetAttributeChangedSignal("GangLook"):Connect(change)
	someone:GetAttributeChangedSignal("Gang"):Connect(function()
		PromptFilter.Refresh()
		change()
	end)
	if someone.Character then
		follow(someone.Character)
	end
end

local started = false
function GangMarks.Start()
	if started then
		return
	end
	started = true
	Players.PlayerAdded:Connect(watch)
	for _, someone in Players:GetPlayers() do
		task.spawn(watch, someone)
	end
	RunService.Heartbeat:Connect(GangMarks.Step)
	task.spawn(function()
		while true do -- a base refeita (cerca nova), o dono que chegou, a placa que nasceu, a coroa que mudou de mão
			local ok, err = pcall(GangMarks.Scan)
			if not ok then
				warn("[GangMarks]", err)
			end
			task.wait(1)
		end
	end)
end

return GangMarks
