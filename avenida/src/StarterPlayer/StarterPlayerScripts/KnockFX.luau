--[[
	KnockFX (ModuleScript em StarterPlayer > StarterPlayerScripts): o nocaute de desenho animado, um jeito por arma, só na tela. O servidor já derrubou
	(o atributo Knocked, a raiz presa no lugar): aqui o corpo roda feito pião, cai feito tábua, voa, vira de ponta-cabeça, afunda feito prego ou leva
	choque, e termina na pose do tonto (o clipe Dizzy), no mesmo lugar em que o servidor deixou. O policial e o segurança feitos no Blender não se levantam no
	fim: do chão (HitShow.Floor) passam direto para o tonto deles, que é sentado.
	  • KnockFX.Start(opts)                  toca o nocaute. opts = { Victim, Weapon, From (onde está quem bateu), Pause, Light, Job }
	  • KnockFX.Wait(victim, job, segundos)  o aviso chegou antes da pancada: a vítima espera em pé
	  • KnockFX.Flash(victim, job)           pisca clara (o acerto que não derruba)
	  • KnockFX.Cap(victim, job, t, altura)  o boné voa e volta para a cabeça
	  • KnockFX.Stop(victim)                 outra cena assume este corpo (a cadeia): o nocaute da rua acaba aqui, sem mexer na pose dele
	  • KnockFX.Count()                      quantos nocautes estão tocando
	Quem mexe nas juntas é o BodyAnim.Pose; os quadros são os do Blender (WeaponClips); as peças são do HitShow e do HitPieces.
	Um ID do dono em Config.Animations com o nome do nocaute (SocoKO, ChineloKO...) toca no lugar; um modelo KO_<arma> em ReplicatedStorage/VFX entra no
	lugar das nossas peças. "Menos movimento" e boneco R6: só o tonto de sempre.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BodyClips = require(Shared:WaitForChild("BodyClips"))
local Config = require(Shared:WaitForChild("Config"))
local Crew = require(Shared:WaitForChild("Crew"))
local HitShow = require(Shared:WaitForChild("HitShow"))
local WeaponMoves = require(Shared:WaitForChild("WeaponMoves"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local HitPieces = require(script.Parent:WaitForChild("HitPieces"))

local KnockFX = {}

type Job = ((number) -> boolean) -> ()
export type Opts = { Victim: Model, Weapon: string, From: Vector3, Pause: number, Light: boolean, Job: Job }

local FLOOR = 3.19 -- do chão à raiz no boneco dos quadros
local IN, OUT, TURN = 0.05, 0.25, 0.35 -- entra num instante; no fim solta para o tonto, já virado como o servidor deixou
local SIT = 0.45 -- do chão para sentado (quem tem Body): vira e senta de uma vez
local GLOWS = 4 -- corpos brilhando ao mesmo tempo
local HATS = { Hat = true, Cap = true }

local live: { [Model]: { id: number } } = {}
local stand: { [string]: CFrame } = {}
for _, joint in { "Root", "Waist", "Neck", "RightShoulder", "RightElbow", "RightWrist", "LeftShoulder", "LeftElbow", "LeftWrist", "RightHip", "RightKnee", "RightAnkle", "LeftHip", "LeftKnee", "LeftAnkle" } do
	stand[joint] = CFrame.identity
end

---------------------------------------------------------------------
-- O corpo que pisca, chamusca e mostra os ossos
---------------------------------------------------------------------

local glows: { Highlight } = {}
local glowing: { [Model]: Highlight } = {}

local function tint(victim: Model, color: { number }?, k: number)
	local one = glowing[victim]
	if not color or k <= 0.02 then
		if one then
			glowing[victim] = nil
			one.Adornee = nil
			one.Enabled = false
			table.insert(glows, one)
		end
		return
	end
	if not one then
		local n = 0
		for _ in glowing do
			n += 1
		end
		if n >= GLOWS then
			return
		end
		one = table.remove(glows)
		if not one then
			local fresh = Instance.new("Highlight")
			fresh.Name = "HitGlow"
			fresh.DepthMode = Enum.HighlightDepthMode.Occluded
			fresh.OutlineTransparency = 1
			fresh.Parent = FX.Folder()
			one = fresh
		end
		local light = one :: Highlight
		light.Adornee = victim
		light.Enabled = true
		glowing[victim] = light
	end
	local light = one :: Highlight
	light.FillColor = Color3.fromRGB(color[1], color[2], color[3])
	light.FillTransparency = 1 - k
end

function KnockFX.Flash(victim: Model, job: Job)
	job(function(t: number): boolean
		if live[victim] then
			return false -- caiu: quem pinta agora é o nocaute
		end
		local on = t < 0.08 and victim.Parent ~= nil
		tint(victim, if on then { 255, 252, 240 } else nil, 0.85 * (1 - t / 0.1))
		return on
	end)
end

local function bones(victim: Model): { any }
	local list = {}
	for _, bone in HitShow.Bones do
		local limb = victim:FindFirstChild(bone[1])
		if limb and limb:IsA("BasePart") then
			local s = limb.Size
			local size, at = bone[2], bone[3]
			table.insert(list, { Name = bone[4], CF = limb.CFrame * CFrame.new(at[1] * s.X, at[2] * s.Y, at[3] * s.Z), Size = Vector3.new(size[1] * s.X, size[2] * s.Y, size[3] * s.Z), Alpha = 0, Color = bone[5] })
		end
	end
	return list
end

---------------------------------------------------------------------
-- O boné
---------------------------------------------------------------------

local flying: { [Model]: boolean } = {}

-- as peças do chapéu: o acessório do tipo chapéu, ou o que o uniforme soldou no alto da cabeça; o boneco feito no Blender diz quais são na ficha (Hat)
local function hatOf(victim: Model, head: BasePart): { BasePart }
	local out = {}
	local person, wear = Crew.Find(Config, victim:GetAttribute("Body")), victim:FindFirstChild("Wear")
	if person and wear then
		for _, d in wear:GetChildren() do
			if d:IsA("BasePart") and d.Transparency < 0.9 and person.Hat and table.find(person.Hat, d.Name) then
				table.insert(out, d)
			end
		end
		return out
	end
	for _, d in victim:GetDescendants() do
		if d:IsA("BasePart") and d ~= head and d.Transparency < 0.9 then
			local holder = d.Parent
			if holder and holder:IsA("Accessory") then
				if holder.AccessoryType == Enum.AccessoryType.Hat then
					table.insert(out, d)
				end
			elseif d:FindFirstChild("UniformWeld") or (holder and HATS[holder.Name]) then
				local at = head.CFrame:PointToObjectSpace(d.Position)
				if at.Y > head.Size.Y * 0.2 and math.abs(at.X) < head.Size.X * 0.8 and at.Y < head.Size.Y * 2 then
					table.insert(out, d)
				end
			end
		end
	end
	return out
end

function KnockFX.Cap(victim: Model, job: Job, time: number, tall: number)
	local head = victim:FindFirstChild("Head")
	if flying[victim] or not (head and head:IsA("BasePart")) then
		return
	end
	local list = hatOf(victim, head)
	if #list == 0 or #list > 8 then
		return
	end
	flying[victim] = true
	local copies = {}
	local from, middle = head.CFrame, Vector3.zero
	for _, part in list do
		local copy = part:Clone()
		for _, d in copy:GetDescendants() do
			if not (d:IsA("DataModelMesh") or d:IsA("Decal") or d:IsA("SurfaceAppearance")) then
				d:Destroy()
			end
		end
		copy.Anchored, copy.CanCollide, copy.CanTouch, copy.CanQuery, copy.CastShadow = true, false, false, false, false
		copy.Parent = FX.Folder()
		local at = from:ToObjectSpace(part.CFrame)
		middle += at.Position / #list
		table.insert(copies, { part = copy, at = at })
		part.LocalTransparencyModifier = 1
	end
	job(function(t: number): boolean
		local on = t < time and victim.Parent ~= nil and head.Parent ~= nil
		if on then
			local fly = HitShow.Cap(t, time, tall)
			-- a cambalhota é em volta do meio do boné, e acaba de pé na cabeça
			local at = from:Lerp(head.CFrame, fly[1]) + Vector3.new(0, fly[2], 0)
			at *= CFrame.new(middle) * CFrame.Angles(fly[3], 0, math.sin(fly[3]) * 0.5) * CFrame.new(-middle)
			for _, c in copies do
				c.part.CFrame = at * c.at
			end
			return true
		end
		flying[victim] = nil
		for _, c in copies do
			c.part:Destroy()
		end
		for _, part in list do
			part.LocalTransparencyModifier = 0
		end
		return false
	end)
end

---------------------------------------------------------------------
-- O nocaute
---------------------------------------------------------------------

local function release(victim: Model)
	live[victim] = nil
	BodyAnim.Pose(victim, nil)
	tint(victim, nil, 0)
end

function KnockFX.Wait(victim: Model, job: Job, seconds: number)
	if live[victim] then
		return
	end
	local me = { id = 0 }
	live[victim] = me
	BodyAnim.Pose(victim, stand, 1)
	job(function(t: number): boolean
		if live[victim] ~= me then
			return false -- a pancada chegou
		end
		if t >= seconds or not victim.Parent then
			release(victim)
			return false
		end
		return true
	end)
end

function KnockFX.Start(opts: Opts): boolean
	local victim, weapon, light = opts.Victim, opts.Weapon, opts.Light
	local name = weapon .. "KO"
	local clip, move = WeaponMoves.Clips[name], WeaponMoves.Moves[name]
	local humanoid = victim:FindFirstChildOfClass("Humanoid")
	local root = victim:FindFirstChild("HumanoidRootPart")
	local head = victim:FindFirstChild("Head")
	if not (clip and move and humanoid and root and root:IsA("BasePart") and head and head:IsA("BasePart")) or humanoid.RigType == Enum.HumanoidRigType.R6 then
		if live[victim] then
			release(victim)
		end
		return false
	end
	local me = { id = 1 }
	live[victim] = me
	local own = BodyAnim.HasId(name, victim) -- a animação do dono do jogo para este nocaute
	if own then
		BodyAnim.Pose(victim, nil)
		BodyAnim.Play(victim, name)
	end
	local s = root.Size.Y / 2
	local way = root.CFrame:VectorToObjectSpace(opts.From - root.Position)
	local yaw = if math.abs(way.X) + math.abs(way.Z) > 0.05 then math.atan2(-way.X, -way.Z) else 0 -- o -Z dos quadros é quem bateu
	local length = move.Length
	local down = if victim:GetAttribute("Body") then HitShow.Floor[weapon] else nil
	local last = if down then down + SIT else length -- até quando o corpo é do nocaute; as peças ficam até o fim dele
	local over = math.max(length, last) + opts.Pause
	local floor = root.Position.Y - s - humanoid.HipHeight
	local base = CFrame.new(root.Position.X, floor + FLOOR, root.Position.Z) * root.CFrame.Rotation * CFrame.Angles(0, yaw, 0)
	local board = HitPieces.Board()
	local extra = if light or not HitShow.HasBones(weapon) then nil else HitPieces.Board()
	local slot = FX.Template("KO_" .. weapon, base)
	local out, joints, spots = {}, {}, {}
	local thumps = HitShow.Thumps[weapon] or {}
	local nextThump = 1
	local size = math.clamp(head.Size.Y / 1.2, 0.6, 1.5)
	local ended = false
	KnockFX.Cap(victim, opts.Job, length - 0.42, 3.4)
	local function stop()
		ended = true
		board.Clear()
		if extra then
			extra.Clear()
		end
		if live[victim] == me then
			release(victim)
		end
	end
	local function frame(t: number): boolean
		local up = (victim:GetAttribute("Knocked") ~= true and t > 0.5) or (root.Position - base.Position).Magnitude > 60 -- levantou antes da hora, ou foi levado (a cadeia)
		if live[victim] ~= me or not victim.Parent or not root.Parent or t >= over or up then
			stop()
			return false
		end
		local e = math.max(0, t - opts.Pause)
		if not own then
			local pose = BodyClips.Sample(clip, if down then math.min(e, down) else e, out)
			for joint, v in pose do
				joints[joint] = CFrame.new(v[4] * s, v[5] * s, v[6] * s) * CFrame.Angles(v[1], v[2], v[3])
			end
			if t < opts.Pause then -- o susto: treme parado enquanto o golpe segura
				local k = if math.floor(t * 60) % 2 == 0 then 0.07 else -0.07
				joints.Root = CFrame.new(k, 0, k * 0.6) * (joints.Root or CFrame.identity)
			end
			local turn = if down then SIT else TURN
			local u = math.clamp((e - (last - turn)) / turn, 0, 1)
			joints.Root = CFrame.Angles(0, yaw * (1 - u * u * (3 - 2 * u)), 0) * (joints.Root or CFrame.identity)
			BodyAnim.Pose(victim, joints, math.min(1, t / IN) * math.clamp((last - e) / (if down then SIT else OUT), 0, 1))
		end
		local look = HitShow.Look(weapon, t)
		if look.Flash > 0 then
			tint(victim, { 255, 252, 240 }, look.Flash * 0.85)
		else
			tint(victim, { 40, 32, 44 }, look.Dark)
		end
		if extra then
			extra.Draw(CFrame.identity, if look.Bones then bones(victim) else {})
		end
		if not slot then
			spots.Head = head.CFrame * CFrame.new(0, 0, -0.6 * (head.Size.Z / 1.2 - 1))
			spots.Halo = CFrame.new(head.Position + Vector3.new(0, (size - 1) * 0.6, 0))
			board.Draw(base, HitShow.Knock(weapon, e, light), spots)
		end
		while thumps[nextThump] and e >= thumps[nextThump] do
			FX.Sound("Slip", root.Position, 0.5 - 0.12 * nextThump, 0.8)
			nextThump += 1
		end
		return true
	end
	opts.Job(function(t: number): boolean
		if ended then
			return false
		end
		local ok, on = pcall(frame, t)
		if not ok then -- um erro nunca deixa ninguém preso numa pose
			stop()
			error(on, 0)
		end
		return on
	end)
	return true
end

function KnockFX.Stop(victim: Model)
	live[victim] = nil -- o quadro seguinte vê que não é mais dele e recolhe as peças
	tint(victim, nil, 0)
end

function KnockFX.Count(): number
	local n = 0
	for _ in live do
		n += 1
	end
	return n
end

return KnockFX
