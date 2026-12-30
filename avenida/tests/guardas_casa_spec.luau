--[[
	Os cinco seguranças da casa (Config.GuardLook.Kinds.Casa*, Outfit "House"), com o GuardBody DE VERDADE rodando no Lune: o boneco que o Roblox montaria é um R15 de
	mentira com as medidas de verdade (tools/preview/boneco_r15.json), escalado pelo HumanoidDescription que o GuardBody pediu.
	- sem os modelos (ID 0), cada peça sai na versão simples dela, no membro certo, sem flutuar, e o corpo de blocos também veste;
	- com os modelos do Blender (de mentira: a Pivot e um cubo em cada centro do models.json), cada cor vai para o lugar dela, escalada pelo membro;
	- a peça com Both entra dos dois lados, espelhada; a que traz a cara apaga a cara lisa do Roblox; a cor da pele é sempre a do tipo;
	- os outros seguranças continuam como eram.
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local Instance, CFrame, Vector3, Color3, Enum = roblox.Instance, roblox.CFrame, roblox.Vector3, roblox.Color3, roblox.Enum
local BODY = "avenida/src/ServerScriptService/Game/GuardBody.luau"
local RIG = "avenida/tools/preview/boneco_r15.json"
local MODELS = "avenida/art/blender/out/models.json"
local KINDS = { "CasaZe", "CasaNeide", "CasaTonhao", "CasaTrovao", "CasaCavaleiro" }

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	local look = Config.GuardLook
	local rig = serde.decode("json", fs.readFile(RIG))

	-- o R15 em pé (o chão em y = 0), com os tamanhos e as cores do HumanoidDescription, como o Roblox entrega
	local PAINT = { Head = "HeadColor", UpperTorso = "TorsoColor", LowerTorso = "TorsoColor" }
	for _, side in { "Left", "Right" } do
		for _, part in { "UpperArm", "LowerArm", "Hand" } do
			PAINT[side .. part] = side .. "ArmColor"
		end
		for _, part in { "UpperLeg", "LowerLeg", "Foot" } do
			PAINT[side .. part] = side .. "LegColor"
		end
	end
	local function makeRig(desc: any): any
		local wide = Vector3.new(desc.WidthScale, desc.HeightScale, desc.DepthScale)
		local headScale = Vector3.one * desc.HeadScale
		local model = Instance.new("Model")
		local parts = {}
		for name, size in rig.parts do
			local p = Instance.new("Part")
			p.Name = name
			p.Size = Vector3.new(size[1], size[2], size[3]) * (if name == "Head" then headScale else wide)
			if PAINT[name] then
				p.Color = desc[PAINT[name]]
			end
			p.Parent = model
			parts[name] = p
		end
		local face = Instance.new("Decal")
		face.Name = "face"
		face.Parent = parts.Head
		parts.HumanoidRootPart.CFrame = CFrame.new(0, (rig.hip + 1) * desc.HeightScale, 0)
		local placed = { HumanoidRootPart = true }
		for _ = 1, 8 do
			for _, j in rig.joints do
				if placed[j[1]] and not placed[j[2]] then
					local c0, c1 = Vector3.new(j[3][1], j[3][2], j[3][3]) * wide, Vector3.new(j[4][1], j[4][2], j[4][3]) * (if j[2] == "Head" then headScale else wide)
					parts[j[2]].CFrame = parts[j[1]].CFrame * CFrame.new(c0 - c1)
					placed[j[2]] = true
				end
			end
		end
		for name in rig.parts do
			assert(placed[name], name .. " solto no boneco de teste")
		end
		Instance.new("BodyColors").Parent = model
		Instance.new("Humanoid").Parent = model
		return model
	end

	local warnings = {}
	local seen: any = nil -- o último HumanoidDescription pedido
	local broken = false -- o Roblox "dá erro" (corpo de blocos)
	local function load(models: any?): any
		local services = {
			Players = { CreateHumanoidModelFromDescription = function(_, desc)
				if broken then
					error("sem R15")
				end
				seen = { Height = desc.HeightScale, Width = desc.WidthScale, Depth = desc.DepthScale, Head = desc.HeadScale }
				return makeRig(desc)
			end },
			ReplicatedStorage = {
				Shared = { Config = "Config", Crew = "Crew", Strings = "Strings", ModelStore = "ModelStore" },
				FindFirstChild = function(_, name)
					return if name == "Models3D" then models else nil
				end,
			},
		}
		return luau.load(fs.readFile(BODY), {
			debugName = "GuardBody",
			environment = setmetatable({
				game = { GetService = function(_, name)
					return services[name] or error("serviço " .. name)
				end },
				script = { Parent = { CraftedBody = "CraftedBody", PoliceBody = "PoliceBody", BeastBody = "BeastBody" } },
				require = function(name)
					if name == "CraftedBody" or name == "PoliceBody" or name == "BeastBody" then
						return {} -- (aqui é o corpo de reserva: o feito no Blender, da ficha KeeperLook, é do bonecos_spec)
					end
					if name == "ModelStore" then
						return { Find = function(which) return if models then models:FindFirstChild(which) else nil end }
					end
					return if name == "Config" then setmetatable({ KeeperLook = false } :: any, { __index = Config }) elseif name == "Strings" then Strings elseif name == "Crew" then t.require("ReplicatedStorage/Shared/Crew") else error("require " .. tostring(name))
				end,
				Instance = Instance, CFrame = CFrame, Vector3 = Vector3, Color3 = Color3, Enum = Enum, UDim2 = roblox.UDim2, Vector2 = roblox.Vector2,
				task = { spawn = function(f)
					f()
				end, wait = function() end },
				typeof = function(v)
					return if type(v) == "userdata" and pcall(function()
						return v.ClassName
					end) then "Instance" else type(v)
				end,
				warn = function(...)
					table.insert(warnings, table.concat({ ... } :: any, " "))
				end,
			}, { __index = _G }) :: any,
		})()
	end

	local function close(a: any, b: any, eps: number?): boolean
		return (a - b).Magnitude <= (eps or 1e-3)
	end
	local function same(a: any, c: { number }): boolean
		return math.round(a.R * 255) == c[1] and math.round(a.G * 255) == c[2] and math.round(a.B * 255) == c[3]
	end
	-- os cantos da caixa de uma peça, no frame `at`
	local function box(p: any, at: any): (any, any)
		local lo, hi = Vector3.one * math.huge, Vector3.one * -math.huge
		for i = 0, 7 do
			local s = Vector3.new(if i % 2 == 0 then -1 else 1, if i // 2 % 2 == 0 then -1 else 1, if i // 4 == 0 then -1 else 1)
			local q = at:PointToObjectSpace(p.CFrame:PointToWorldSpace(p.Size * s / 2))
			lo, hi = lo:Min(q), hi:Max(q)
		end
		return lo, hi
	end
	-- as pastas da peça `name` (duas na que tem Both)
	local function groups(model: any, name: string): { any }
		local out = {}
		for _, g in model:FindFirstChild("Uniform"):GetChildren() do
			if g.Name == name and g:IsA("Model") then
				table.insert(out, g)
			end
		end
		return out
	end
	-- tudo o que é roupa: soldado, no lugar da solda, sem colidir nem pesar, e nada debaixo do chão
	local function sound(model: any, who: string, floor: number)
		local count = 0
		for _, p in model:FindFirstChild("Uniform"):GetDescendants() do
			if p:IsA("BasePart") then
				count += 1
				local weld = p:FindFirstChild("UniformWeld")
				t.check(weld ~= nil and weld.Part1 == p and weld.Part0.Parent == model, who .. ": " .. p.Name .. " soldada num membro")
				t.check(close((weld.Part0.CFrame * weld.C0).Position, p.CFrame.Position), who .. ": " .. p.Name .. " no lugar da solda")
				t.check(not p.CanCollide and not p.CanQuery and not p.CanTouch and p.Massless and not p.Anchored, who .. ": " .. p.Name .. " é só enfeite")
				local lo = box(p, CFrame.new())
				t.check(lo.Y >= floor, ("%s: %s a %.2f do chão"):format(who, p.Name, lo.Y))
				t.check(p.Size.X > 0.02 and p.Size.Y > 0.02 and p.Size.Z > 0.02 and p.Size.Magnitude < 9, who .. ": " .. p.Name .. " de tamanho esquisito")
			end
		end
		return count
	end
	-- a peça que serve dos dois lados: a da esquerda é o espelho da da direita (os centros, em volta do meio do corpo)
	local function mirrored(model: any, name: string, who: string)
		local pair = groups(model, name)
		t.eq(#pair, 2, who .. ": " .. name .. " dos dois lados")
		if #pair == 2 then
			local right, left = pair[1]:GetChildren(), pair[2]:GetChildren()
			t.eq(#left, #right, who .. ": " .. name .. " inteira dos dois lados")
			local lo1, hi1, lo2, hi2 = Vector3.one * 99, Vector3.one * -99, Vector3.one * 99, Vector3.one * -99
			for i, p in right do
				local a, b = box(p, CFrame.new())
				lo1, hi1 = lo1:Min(a), hi1:Max(b)
				a, b = box(left[i], CFrame.new())
				lo2, hi2 = lo2:Min(a), hi2:Max(b)
			end
			t.check(math.abs(lo1.X + hi2.X) < 0.02 and math.abs(hi1.X + lo2.X) < 0.02, who .. ": " .. name .. " espelhada")
			t.check(math.abs(lo1.Y - lo2.Y) < 0.02 and math.abs(hi1.Z - hi2.Z) < 0.03, who .. ": " .. name .. " na mesma altura")
			local cross = if string.find(look.Gear[name].Part, "Foot") then 0.25 else 0 -- os pés encostam um no outro: a pantufa, maior que o pé, passa um pouco do meio
			t.check(lo1.X > -cross and hi2.X < cross, ("%s: %s um de cada lado (%.2f)"):format(who, name, lo1.X))
		end
	end

	-- 1. sem os modelos: a versão simples de cada peça -------------------------------------------------------------------------------
	local GuardBody = load(nil)
	for index, kind in KINDS do
		local k = look.Kinds[kind]
		local model = GuardBody.Build("Guarda", kind, index)
		t.check(model:FindFirstChild("UpperTorso") ~= nil, kind .. ": é o R15")
		t.eq(model.Name, "Guarda", kind .. ": o nome")
		for i, asked in { seen.Height, seen.Width, seen.Depth, seen.Head } do
			t.check(math.abs(asked - (k.Scale[i] or k.Head)) < 1e-5, kind .. ": o tamanho pedido ao Roblox")
		end
		sound(model, kind, -0.03)
		for _, name in k.Gear do
			local row = look.Gear[name]
			if name == "Oculos" or name == "Ponto" then
				t.eq(#groups(model, name), 0, kind .. ": " .. name .. " é o de código")
				t.check(model.Uniform:FindFirstChild(if name == "Oculos" then "Glasses" else "Earpiece") ~= nil, kind .. ": " .. name .. " feito por código")
			elseif row.Both then
				mirrored(model, name, kind)
			else
				t.eq(#groups(model, name), 1, kind .. ": " .. name .. " simples")
			end
			for _, g in groups(model, name) do
				local touches = false
				for _, p in g:GetChildren() do
					local limb = p.UniformWeld.Part0
					t.eq(string.gsub(limb.Name, "^Left", "Right"), (string.gsub(row.Part, "^Left", "Right")), kind .. ": " .. name .. " no membro dela")
					local lo, hi = box(p, limb.CFrame)
					touches = touches or (lo:Max(limb.Size / -2) - hi:Min(limb.Size / 2)):Max(Vector3.zero).Magnitude < 0.02
				end
				t.check(touches, kind .. ": " .. name .. " encosta no corpo")
			end
		end
		-- as cores do corpo: a pele do tipo, seja qual for o número dele
		t.check(same(model.Head.Color, k.Skin), kind .. ": a pele é a dele")
		t.check(same(model.RightHand.Color, k.Gloves or k.Skin), kind .. ": a mão")
		t.check(same(model.LowerTorso.Color, k.Hips or k.Pants), kind .. ": o quadril")
		t.check(same(model.LeftFoot.Color, k.Shoes), kind .. ": o sapato")
		t.check(same(model.RightUpperLeg.Color, k.Pants), kind .. ": a coxa")
		t.check(same(model.RightLowerLeg.Color, if k.Shorts then k.Skin else k.Boots or k.Pants), kind .. ": a canela")
		t.check(same(model.LeftUpperArm.Color, if k.BareArms then k.Skin else k.Shirt), kind .. ": a manga")
		t.check(same(model.LeftLowerArm.Color, if k.BareArms or k.ShortSleeves then k.Skin else k.Shirt), kind .. ": o antebraço")
		t.eq(model.Head.face.Transparency, 0, kind .. ": sem a cara do Blender, a do Roblox fica")
		t.check(same(GuardBody.Build("Outro", kind, index + 3).Head.Color, k.Skin), kind .. ": é sempre a mesma pessoa")
	end

	-- 2. o corpo de blocos (o Roblox não montou o R15) também é reconhecível -----------------------------------------------------------
	broken = true
	local before = #warnings
	for index, kind in KINDS do
		local model = GuardBody.Build("Guarda", kind, index)
		t.check(model:FindFirstChild("Torso") ~= nil, kind .. ": o corpo de blocos")
		t.check(model:FindFirstChild("Cap") == nil and model:FindFirstChild("Badge") == nil, kind .. ": sem o boné de polícia")
		sound(model, kind .. " de blocos", -0.12)
		for _, name in look.Kinds[kind].Gear do
			if look.Gear[name].Both then
				mirrored(model, name, kind .. " de blocos")
			elseif name ~= "Oculos" and name ~= "Ponto" then
				t.eq(#groups(model, name), 1, kind .. " de blocos: " .. name)
			end
		end
	end
	t.eq(#warnings - before, #KINDS, "um aviso por boneco que o Roblox não montou, e nenhum outro")
	broken = false

	-- 3. com os modelos do Blender: um cubinho no centro de cada cor, no lugar em que o Blender desenhou ------------------------------------
	local models = Instance.new("Folder")
	local drawn = {}
	for _, row in serde.decode("json", fs.readFile(MODELS)) do
		if row.attach then
			drawn[row.name] = row
			local m = Instance.new("Model")
			m.Name = row.name
			for part, c in row.part_centers do
				local p = Instance.new("Part")
				p.Name = part
				p.Size = Vector3.one * 0.2
				p.CFrame = CFrame.new(40, 7, -3) * CFrame.new(c[1], c[2], c[3]) -- a Pivot não chega na origem do mundo
				p.Parent = m
			end
			m.Parent = models
		end
	end
	GuardBody = load(models)
	before = #warnings
	for index, kind in KINDS do
		local k = look.Kinds[kind]
		local model = GuardBody.Build("Guarda", kind, index)
		sound(model, kind .. " do Blender", -0.2)
		local face = false
		for _, name in k.Gear do
			local row, piece = look.Gear[name], drawn[name]
			face = face or row.Face == true
			local all = groups(model, name)
			t.eq(#all, if row.Both then 2 else 1, kind .. ": " .. name .. " do Blender")
			for _, g in all do
				local seenParts = 0
				for _, p in g:GetChildren() do
					seenParts += 1
					local limb = p.UniformWeld.Part0
					local left = row.Both ~= nil and string.sub(limb.Name, 1, 4) == "Left"
					local turned = left and row.Both == "Turn"
					local c, size = piece.part_centers[p.Name], look.R15[limb.Name]
					local scale = limb.Size / Vector3.new(size[1], size[2], size[3])
					local want = Vector3.new((if left then -row.Offset[1] else row.Offset[1]) + (if turned then -c[1] else c[1]), row.Offset[2] + c[2], row.Offset[3] + (if turned then -c[3] else c[3])) * scale
					t.check(close(limb.CFrame:PointToObjectSpace(p.CFrame.Position), want, 2e-3), kind .. ": " .. name .. "/" .. p.Name .. " em " .. limb.Name)
				end
				local count = -1 -- sem a Pivot
				for _ in piece.part_centers do
					count += 1
				end
				t.eq(seenParts, count, kind .. ": " .. name .. " com todas as cores e sem a Pivot")
			end
		end
		t.eq(model.Head.face.Transparency, if face then 1 else 0, kind .. ": a cara lisa some por baixo da desenhada")
		t.check(model.Uniform:FindFirstChild("Glasses") == nil and model.Uniform:FindFirstChild("Earpiece") == nil, kind .. ": sem óculos em dobro")
	end
	t.eq(#warnings, before, "nenhum aviso com os modelos")

	-- 4. os outros continuam como eram -------------------------------------------------------------------------------------------
	for _, plain in { load(nil), load(models) } do
		local agent = plain.Build("Guarda", "Joalheria", 2)
		local bare = plain == GuardBody
		t.check(same(agent.Head.Color, look.Skins[2]), "o agente tem a pele do número dele")
		t.check(same(agent.LeftFoot.Color, look.Shoes), "o agente de sapato preto")
		t.check(bare or agent.Uniform:FindFirstChild("ShirtFront") ~= nil, "o agente de camisa")
		t.eq(agent.Head.face.Transparency, 0, "o agente com a cara do Roblox")
		local lifeguard = plain.Build("Guarda", "SalvaVidas", 1)
		t.check(same(lifeguard.RightUpperArm.Color, look.Kinds.SalvaVidas.Shirt) and same(lifeguard.RightLowerArm.Color, look.Skins[1]), "o salva-vidas de manga curta")
		t.check(same(lifeguard.RightFoot.Color, look.Skins[1]), "e descalço")
		local granny = plain.Build("Guarda", "Lurdinha", 1)
		t.check(granny.Uniform:FindFirstChild("Bun") ~= nil and granny.Uniform:FindFirstChild("FlipFlop") ~= nil, "a Lurdinha da polícia é a de sempre")
		sound(agent, "Joalheria", -0.2)
		sound(granny, "Lurdinha", -0.2)
	end
	local agent = load(nil).Build("Guarda", "Joalheria", 2)
	for _, name in { "Glasses", "Earpiece", "EarCord", "Tie" } do
		t.check(agent.Uniform:FindFirstChild(name) ~= nil, "o agente sem os modelos: " .. name .. " feito por código")
	end
end
