--[[
	TreadmillStage (ModuleScript em StarterPlayer > StarterPlayerScripts): o cenário dos quatro mini-jogos novos da esteira (LASER!, COFRE!, CHINELADA!
	e PILHA!) na tela. O que aparece e onde é a conta do Shared/TreadmillSets; aqui cada coisa vira um modelo, e o que acontece uma vez só (Sets.Cues) vira
	som, faísca e o corpo dele, como diz o Config.FX.TreadmillSets.Cues. Quem chama é o TreadmillGames, um palco por jogo.
	  TreadmillStage.New({ Frame, Folder, Game, Mine, Body }) -> Stage   Frame = a esteira (TreadmillFX.FrameOf); Folder = onde as peças moram; Mine = quem
	                                          joga é a pessoa (só ela ouve); Body() -> o personagem de quem joga
	  stage.Step(presses, t, still) -> { Cue }   desenha o instante t e devolve o que aconteceu agora (a conta e o placar são do TreadmillGames)
	  stage.Drop()                            some com o que ficou no corpo dele
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Sets = require(Shared:WaitForChild("TreadmillSets"))
local Toys = require(Shared:WaitForChild("TreadmillToys"))
local BodyAnim = require(script.Parent:WaitForChild("BodyAnim"))
local FX = require(script.Parent:WaitForChild("FX"))
local Parts = require(script.Parent:WaitForChild("TreadmillParts"))

local TreadmillStage = {}

local V, S = Config.FX.TreadmillPlay, Config.FX.TreadmillSets
local BOLT = "JogoTrava"
local LOOT = { "Moeda", "Nota", "Moeda" } -- o que voa do cofre, um de cada vez

type Live = { thing: string?, model: Model?, part: BasePart?, lift: number, scale: number, size: number, sizes: Parts.Sizes?, stretch: Vector3?, seen: number }
export type Stage = { Step: ({ any }, number, boolean) -> { any }, Drop: () -> () }

local random = Random.new()

local function color(rgb: { number }): Color3
	return Color3.fromRGB(rgb[1], rgb[2], rgb[3])
end

function TreadmillStage.New(o: { Frame: CFrame, Folder: Folder, Game: any, Mine: boolean, Body: () -> Model? }): Stage
	local frame, folder, game_ = o.Frame, o.Folder, o.Game
	local live: { [string]: Live } = {}
	local round = 0
	local cues: { any }, count, last = {}, -1, nil :: any
	local played: { [string]: boolean } = {}
	local streak = 0
	local bones: { { limb: BasePart, model: Model } } = {}
	local hidden: { [any]: number } = {}
	local shockedAt = -math.huge

	local function low(): boolean
		return Players.LocalPlayer:GetAttribute("LowGfx") == true
	end

	local function fresh(node: any): Live
		if node.Thing then
			local model, lift, scale = Parts.Make(node.Thing)
			model.Name = node.Key
			model.Parent = folder
			return { thing = node.Thing, model = model, part = nil, lift = lift, scale = scale, size = 0, sizes = nil, stretch = nil, seen = 0 }
		end
		local size = Vector3.new(node.Size[1], node.Size[2], node.Size[3])
		local shape = if node.Shape == "Cylinder" then Enum.PartType.Cylinder elseif node.Shape == "Ball" and size.X == size.Y and size.Y == size.Z then Enum.PartType.Ball else nil
		local part = FX.Block(folder, size, node.Color, shape)
		part.Name = node.Key
		if node.Shape == "Ball" and not shape then
			local mesh = Instance.new("SpecialMesh")
			mesh.MeshType = Enum.MeshType.Sphere
			mesh.Parent = part
		end
		return { thing = nil, model = nil, part = part, lift = 0, scale = 1, size = 1, sizes = nil, stretch = nil, seen = 0 }
	end

	local function put(node: any, at: CFrame)
		local thing = live[node.Key]
		if thing and thing.thing ~= node.Thing then -- a mesma vaga com outra coisa
			(thing.model or thing.part :: any):Destroy()
			thing = nil :: any
		end
		if not thing then
			thing = fresh(node)
			live[node.Key] = thing
		end
		thing.seen = round
		local model, part = thing.model, thing.part
		if part then
			part.Size = Vector3.new(node.Size[1], node.Size[2], node.Size[3])
			part.Color = color(node.Color)
			part.Material = if node.Neon then Enum.Material.Neon else Enum.Material.SmoothPlastic
			part.Transparency = node.Alpha or 0
			part.CFrame = at
		elseif model then
			local scale = node.Scale or 1
			local wide = node.Stretch
			if wide or thing.stretch then -- estica peça por peça (só quem precisa: a sacola e as cabeças)
				local k = if wide then Vector3.new(wide[1], wide[2], wide[3]) * scale else Vector3.one * scale
				if not thing.sizes then
					model:ScaleTo(thing.scale)
					thing.sizes = Parts.Sizes(model)
				end
				if thing.stretch and (thing.stretch :: Vector3 - k).Magnitude < 0.004 then
					model:PivotTo(at)
				else
					thing.stretch = k
					Parts.Stretch(model, thing.sizes :: Parts.Sizes, at, k.X, k.Y, k.Z)
				end
				return
			end
			if math.abs(thing.size - scale) > 0.004 then
				thing.size = scale
				model:ScaleTo(thing.scale * scale)
			end
			model:PivotTo(at * CFrame.new(0, thing.lift * scale, 0))
		end
	end

	-- o raio-x: o corpo some, os ossos aparecem no lugar de cada membro e tremem com ele
	local function boned(on: boolean)
		if on and #bones == 0 then
			local body = o.Body()
			for _, limb in if body then body:GetChildren() else {} do
				if limb:IsA("BasePart") and limb.Name ~= "HumanoidRootPart" then
					local rows = Toys.Bones(limb.Name, { limb.Size.X, limb.Size.Y, limb.Size.Z })
					local model = Parts.FromRows(rows)
					model.Name = "Osso"
					model:PivotTo(limb.CFrame)
					model.Parent = folder
					table.insert(bones, { limb = limb, model = model })
				end
			end
			for _, d in if body then body:GetDescendants() else {} do
				if d:IsA("BasePart") or d:IsA("Decal") then
					hidden[d], d.LocalTransparencyModifier = d.LocalTransparencyModifier, 1
				end
			end
		elseif not on and #bones > 0 then
			for _, bone in bones do
				bone.model:Destroy()
			end
			table.clear(bones)
			for d, was in hidden do
				if d.LocalTransparencyModifier == 1 then
					d.LocalTransparencyModifier = was
				end
			end
			table.clear(hidden)
		end
		for _, bone in bones do
			bone.model:PivotTo(bone.limb.CFrame)
		end
	end

	-- solta uma coisa no ar a partir de um ponto do palco
	local function throw(thing: string, from: CFrame, velocity: Vector3, spin: number, life: number, scale: number)
		local model, _, base = Parts.Make(thing)
		model:ScaleTo(base * scale)
		FX.Toss(model, from, frame:VectorToWorldSpace(velocity), Vector3.new(random:NextNumber(-spin, spin), random:NextNumber(-spin, spin), random:NextNumber(-spin, spin)), life, frame.Position.Y + 0.3)
	end

	local function happen(cue: any)
		local what = S.Cues[game_.Kind][cue.What]
		if not what then
			return
		end
		local at = (frame * CFrame.new(cue.X, cue.Y, cue.Z)).Position
		if what.Flash == "Good" then
			streak += 1
		elseif what.Flash == "Bad" then
			streak = 0
		end
		if what.Clip then
			local body = o.Body()
			local name = if type(what.Clip) == "table" then what.Clip[if (cue.Side or 1) > 0 then 2 else 1] else what.Clip
			if body then
				BodyAnim.Play(body, name)
			end
		end
		if what.Sound and o.Mine then
			FX.Sound(what.Sound[1], nil, what.Sound[2], what.Sound[3] + (what.Rise or 0) * math.min((cue.Streak or streak) - 1, 11))
		end
		if what.Puff then
			FX.Puff(CFrame.new(at) * CFrame.Angles(math.pi / 2, 0, 0), V[what.Puff[1]], what.Puff[2])
		end
		if cue.What == "Zap" then
			shockedAt = cue.At
		elseif cue.What == "Bolt" then -- a trava que não abriu espirra
			throw(BOLT, frame * CFrame.new(cue.X, cue.Y, cue.Z), Vector3.new(random:NextNumber(5, 11), random:NextNumber(8, 16), -cue.Z * 2.4), 12, 1.2, 1)
		elseif cue.What == "Burst" then -- voa moeda e nota em volta dele
			local L = S.Loot
			local many = math.ceil((if low() then L.Low else L.Count) * cue.N / #game_.Items)
			for n = 1, many do
				local a = random:NextNumber(-1.1, 1.1)
				local fast = random:NextNumber(L.Speed[1], L.Speed[2])
				throw(LOOT[n % #LOOT + 1], frame * CFrame.new(cue.X, cue.Y + random:NextNumber(-1, 1), random:NextNumber(-1.4, 1.4)), Vector3.new(fast * math.cos(a), random:NextNumber(L.Rise[1], L.Rise[2]), fast * math.sin(a)), 9, L.Life, 0.8)
			end
		end
	end

	return {
		Step = function(presses: { any }, t: number, still: boolean): { any }
			round += 1
			local root = o.Body()
			local hand = root and (root:FindFirstChild("RightHand") or root:FindFirstChild("Right Arm"))
			for _, node in Sets.Scene(game_, presses, t, still) do
				local a = node.At
				local at = CFrame.new(a[1], a[2], a[3]) * Parts.Turn(a[4], a[5], a[6])
				if not node.Hand then
					put(node, frame * at)
				elseif hand and hand:IsA("BasePart") then
					put(node, hand.CFrame * at)
				end
			end
			for key, thing in live do
				if thing.seen ~= round then
					(thing.model or thing.part :: any):Destroy()
					live[key] = nil
				end
			end
			if count ~= #presses or last ~= presses[#presses] then
				count, last = #presses, presses[#presses]
				cues = Sets.Cues(game_, presses)
			end
			local now = {}
			for _, cue in cues do
				if cue.At > t then
					break
				elseif not played[cue.Key] then
					played[cue.Key] = true
					if t - cue.At < S.Late then
						happen(cue)
						table.insert(now, cue)
					end
				end
			end
			local shock = t - shockedAt
			boned(shock >= 0 and shock < S.Laser.Zap and (still or math.floor(shock / 0.11) % 2 == 0))
			return now
		end,
		Drop = function()
			boned(false)
		end,
	}
end

return TreadmillStage
