--[[
	A fera da polícia (Config.BeastLook): a onça-pintada da tropa.
	- a ficha: uma por zona, só no Bairro Nobre e no Centro Financeiro, no lugar de um dos dois que correm; o esqueleto (BeastRig) fecha e bate com os rótulos do modelo;
	- os clipes (BeastClips): todo tipo existe, o laço emenda, a pata que está no chão anda com o chão e fica nele, a perna sempre chega, o bote sai do chão e o resto não;
	- o corpo montado pelo GuardBody e pelo BeastBody DE VERDADE; sem o modelo, desligada ou com defeito, o policial de sempre no lugar dela;
	- na tela, o GuardLife de verdade a anima e acende os olhos quando ela vê o ladrão.
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local CFrame, Color3, Enum, Instance, Vector3 = roblox.CFrame, roblox.Color3, roblox.Enum, roblox.Instance, roblox.Vector3
local SHARED, GAME, SCREEN = "ReplicatedStorage/Shared/", "avenida/src/ServerScriptService/Game/", "avenida/src/StarterPlayer/StarterPlayerScripts/"
local NEON, PLAIN = Enum.Material.Neon, Enum.Material.SmoothPlastic

return function(t)
	local Config, Crew, Dress = t.require(SHARED .. "Config"), t.require(SHARED .. "Crew"), t.require(SHARED .. "PoliceDress")
	local BeastRig, BeastClips, BodyClips = t.require(SHARED .. "BeastRig"), t.require(SHARED .. "BeastClips"), t.require(SHARED .. "BodyClips")
	local PoliceClips = t.require(SHARED .. "PoliceClips")
	local LOOK = Config.BeastLook
	local ONCA = LOOK.People[1]

	---------------------------------------------------------------- a ficha
	t.eq(#LOOK.People, 1, "uma fera só")
	local zones = 0
	for zone, n in LOOK.Zones do
		zones += 1
		t.check(zone == 5 or zone == 6, "só no Bairro Nobre e no Centro Financeiro: " .. zone)
		t.check(n == 2, "é o segundo: o primeiro continua sendo gente")
	end
	t.eq(zones, 2)
	t.check(Config.Models[ONCA.Model] ~= nil, "tem linha no Config.Models")
	local person, lookName = Crew.Find(Config, ONCA.Id)
	t.check(person == ONCA and lookName == "BeastLook" and Crew.Clips.BeastLook == "BeastClips")
	t.eq(Crew.For(Config, "Policial", 1), nil, "ninguém a sorteia pelo tipo")
	for _, one in { ONCA.Swing, ONCA.Voice.Ready, ONCA.Voice.Down } do
		t.check(Config.Sounds[one.Sound] ~= nil and one.Volume <= 1 and one.Speed > 0.4, one.Sound .. " existe")
	end

	---------------------------------------------------------------- o esqueleto
	local joints = BeastRig.Joints(LOOK.Rig)
	local have = { HumanoidRootPart = true }
	local at: { [string]: { number } } = {}
	for _, j in joints do
		t.check(have[j.parent] == true and not have[j.child], j.name .. ": a mãe vem antes, e cada osso tem uma junta só")
		have[j.child], at[j.name] = true, j.at
	end
	t.eq(#joints, 18)
	for _, name in { "UpperTorso", "LowerTorso", "Head", "RightHand", "LeftHand", "RightFoot", "LeftFoot" } do
		t.check(have[name] == true, "tem " .. name .. ": quem procura a peça pelo nome do R15 acha")
	end
	for name, p in at do
		if string.sub(name, -1) == "R" then
			local q = at[string.sub(name, 1, -2) .. "L"]
			t.check(q[1] == -p[1] and q[2] == p[2] and q[3] == p[3], name .. " tem o espelho")
		end
	end
	for label, want in { TailAPele = "TailA", JawLingua = "Jaw", ArmRPlaca = "RightUpperArm", HandLOuro = "LeftHand", ShinRPele = "RightLowerLeg", HipPinta = "LowerTorso" } do
		t.eq((BeastRig.Bone(label)), want)
	end
	for bone, f in BeastRig.Frames(LOOK.Rig, {}) do
		t.check(math.abs(f[1]) + math.abs(f[2]) + math.abs(f[3]) < 1e-9 and f[4] == 1 and f[8] == 1 and f[12] == 1, bone .. " parado fica no lugar")
	end

	---------------------------------------------------------------- os clipes
	local clips: { [string]: any } = BodyClips.Clips
	BeastClips.Register(clips, LOOK)
	for kind in PoliceClips.Kinds do
		t.check(BeastClips.Kinds[kind] == true and clips[BeastClips.Name(ONCA.Id, kind)] ~= nil, "a onça também tem " .. kind)
	end
	local function frames(kind: string, u: number): { [string]: { number } }
		local clip = BodyClips.Get(BeastClips.Name(ONCA.Id, kind))
		local pose = {}
		for joint, v in BodyClips.Sample(clip, u * clip.Length) do
			pose[joint] = { math.deg(v[1]), math.deg(v[2]), math.deg(v[3]), v[4] or 0, v[5] or 0, v[6] or 0 }
		end
		return BeastRig.Frames(LOOK.Rig, pose)
	end
	local function move(f: { number }, p: { number }): (number, number, number)
		return f[1] + f[4] * p[1] + f[5] * p[2] + f[6] * p[3], f[2] + f[7] * p[1] + f[8] * p[2] + f[9] * p[3], f[3] + f[10] * p[1] + f[11] * p[2] + f[12] * p[3]
	end
	local PAW = { FR = { "RightHand", at.PawR, 1 }, FL = { "LeftHand", at.PawL, 1 }, HR = { "RightFoot", at.HockR, 2 }, HL = { "LeftFoot", at.HockL, 2 } }
	for kind in BeastClips.Kinds do
		local clip = clips[BeastClips.Name(ONCA.Id, kind)]
		if clip.Looped then
			local a, b = frames(kind, 0), frames(kind, 0.99999)
			for bone, f in a do
				for i = 1, 12 do
					t.check(math.abs(f[i] - b[bone][i]) < 0.02, `{kind}: o laço emenda em {bone}`)
				end
			end
		end
	end
	-- a pata no chão anda com o chão, e não afunda nem flutua
	for _, kind in { "Walk", "Run" } do
		local g = BeastClips.Gaits[kind]
		for key, row in PAW do
			local last = nil
			for i = 0, 20 do
				local k = 0.06 + 0.4 * i / 20 -- a primeira metade do apoio: depois disso o calcanhar levanta
				local u = (g.At[key] + g.Duty * k) % 1
				local x, y, z = move(frames(kind, u)[row[1]], { row[2][1], 0, LOOK.Rig.Toe[row[3]] })
				t.check(math.abs(y) < 0.09, ("%s %s: a pata fica no chão (%.2f)"):format(kind, key, y))
				t.check(math.abs(x - row[2][1]) < 0.12, ("%s %s: em linha reta (%.2f)"):format(kind, key, x - row[2][1]))
				if last then
					local want = g.Step * 0.4 / 20
					t.check(math.abs(z - last - want) < 0.09, ("%s %s: anda com o chão (%.3f, era %.3f)"):format(kind, key, z - last, want))
				end
				last = z
			end
		end
	end
	-- cada um dos momentos: a altura da cabeça e das patas diz se ele se lê de longe
	local function height(kind: string, u: number, bone: string, p: { number }): number
		return (select(2, move(frames(kind, u)[bone], p)))
	end
	local SNOUT, RUMP, CHEST = { 0, 3.9, -3.2 }, { 0, 3.4, 4 }, { 0, 1.5, 0.3 }
	local high = height("Idle", 0, "Head", SNOUT)
	t.check(height("Alert", 0.55, "Head", SNOUT) > high + 0.2, "viu o ladrão: levanta a cabeça e ruge")
	t.check(height("Ready", 0.8, "Head", SNOUT) < high - 0.5, "o aviso do bote: abaixa")
	t.check(height("Ready", 0.8, "LowerTorso", RUMP) > height("Ready", 0.8, "Head", SNOUT) - 0.6, "com o traseiro no alto")
	t.check(height("Fly", 0.5, "RightHand", { 1.1, 0, -0.9 }) > 0.9 and height("Fly", 0.5, "RightFoot", { 1.07, 0, 2.6 }) > 0.2, "no bote, as quatro patas saem do chão")
	t.check(height("Down", 0.4, "Head", SNOUT) < 1.4 and height("Down", 0.4, "UpperTorso", CHEST) < 0.6, "errou o bote: de barriga e de queixo no chão")
	t.check(height("Tired", 0.5, "Head", SNOUT) < 1.6 and height("Tired", 0.5, "UpperTorso", CHEST) < 0.5, "perdeu o ladrão na fumaça: deitada, cochilando")
	t.check(height("Gloat", 0.5, "Head", SNOUT) > high + 0.8, "ganhou: sentada, de focinho para o alto")
	t.check(height("SwingA", 0.2, "RightHand", { 1.1, 0.4, -0.9 }) > 1.6, "a patada é no alto")
	t.eq(BeastClips.Eyes(ONCA.Id, "Idle", 0.1), 1)
	t.check(BeastClips.Eyes(ONCA.Id, "Idle", 0.8) < 0.1, "fecha os olhos no bocejo")
	t.check(BeastClips.Rate(ONCA, "Run", 39) > 2 and BeastClips.Rate(ONCA, "Run", 45) < 4, "correndo na velocidade das zonas dela, de duas a quatro passadas por segundo")

	---------------------------------------------------------------- o corpo montado de verdade
	local rows: { [string]: any } = {}
	for _, row in serde.decode("json", fs.readFile("avenida/art/blender/out/models.json")) do
		rows[row.name] = row
	end
	local store = Instance.new("Folder")
	store.Name = "Models3D"
	local function stock(name: string)
		local m = Instance.new("Model")
		m.Name = name
		for label, c in rows[name].part_centers do
			local p = Instance.new("Part")
			p.Name, p.Size, p.CFrame, p.Anchored = label, Vector3.one * 0.2, CFrame.new(12, 4, -9) * CFrame.new(c[1], c[2], c[3]), true
			p.Color, p.Material = Color3.fromHex(string.match(label, "_(%x%x%x%x%x%x)") or "ffffff"), PLAIN
			p.Parent = m
		end
		m.Parent = store
	end
	for _, name in { Config.PoliceLook.Body, "PolMagrela", "PolLurdinha", Config.TroopLook.Body, "Pol2Magrela", "Pol2Lurdinha", ONCA.Model } do
		stock(name)
	end
	local server = Instance.new("Folder")
	local warnings = {}
	local function load(): any
		local made: { [string]: any } = {}
		local services: any = {
			Players = { CreateHumanoidModelFromDescription = function() error("aqui não tem") end },
			ReplicatedStorage = { Shared = setmetatable({}, { __index = function(_, name) return name end }), FindFirstChild = function() return nil end },
			ServerStorage = server,
		}
		local env: any
		local function file(name: string): any
			made[name] = made[name] or luau.load(fs.readFile(GAME .. name .. ".luau"), { debugName = name, environment = env })()
			return made[name]
		end
		env = setmetatable({
			game = { GetService = function(_, name) return services[name] or error("serviço " .. name) end },
			script = { Parent = setmetatable({}, { __index = function(_, name) return "Game/" .. name end }) },
			require = function(name)
				local own = string.match(name, "^Game/(.+)$")
				return if own then file(own) elseif name == "Config" then Config else t.require(SHARED .. name)
			end,
			Instance = Instance, CFrame = CFrame, Vector3 = Vector3, Color3 = Color3, Enum = Enum, UDim2 = roblox.UDim2, Vector2 = roblox.Vector2,
			os = { clock = os.clock }, task = { wait = function() end, spawn = function(f) f() end },
			typeof = function(v) return if type(v) == "userdata" and pcall(function() return v.ClassName end) then "Instance" else type(v) end,
			warn = function(...) table.insert(warnings, table.concat({ ... } :: any, " ")) end,
		}, { __index = _G })
		return file("GuardBody"), file("BeastBody")
	end
	local ids: { [string]: any } = {}
	for name in rows do
		if string.match(name, "^Pol") then
			ids[name], Config.Models[name] = Config.Models[name], 0
		end
	end
	store.Parent = server
	local GuardBody, BeastBody = load()
	t.check(BeastBody.Here(5, 2) and BeastBody.Here(6, 2), "é o segundo das duas últimas zonas")
	for zone = 1, 6 do
		t.check(not BeastBody.Here(zone, 1) and (zone >= 5 or not BeastBody.Here(zone, 2)), "e de mais ninguém: zona " .. zone)
	end

	local onca = GuardBody.Build("Officer_6_2", "Magrela", 1, nil, "Elite", true)
	t.check(onca:GetAttribute("Body") == ONCA.Id and onca:GetAttribute("Outfit") == 1 and onca:GetAttribute("Dress") == ONCA.Id and onca.Name == "Officer_6_2", "a onça no lugar dela")
	local root, humanoid = onca.PrimaryPart, onca:FindFirstChildOfClass("Humanoid")
	t.check(root.Name == "HumanoidRootPart" and root.Size == Vector3.new(2, 2, 1) and humanoid.HipHeight == 2, "a raiz é do tamanho da de gente: anda e apanha como um policial")
	t.check(math.abs(root.CFrame.Position.Y - 3) < 1e-6 and humanoid.HipHeight + root.Size.Y / 2 == 3, "com as patas no chão")
	local motors, whole = 0, 0
	for _, d in onca:GetDescendants() do
		if d:IsA("Motor6D") then
			motors += 1
			local a, b = d.Part0.CFrame * d.C0, d.Part1.CFrame * d.C1
			t.check((a.Position - b.Position).Magnitude < 1e-3, d.Name .. ": a junta fecha")
		elseif d:IsA("BasePart") then
			whole += 1
			t.check(not d.Anchored and d.CanCollide == (d == root) and d.CanTouch == (d == root) and d.Massless == (d ~= root) and d.CanQuery == (d.Parent == onca), d.Name)
		end
	end
	t.eq(motors, #joints)
	local count = 0
	for _ in rows[ONCA.Model].part_centers do
		count += 1
	end
	t.eq(whole, count, "todas as peças do modelo, menos a Pivot, e mais a raiz")
	for _, p in onca.Wear:GetChildren() do
		t.check((BeastRig.Bone(p.Name)) ~= nil and p:FindFirstChildOfClass("Weld") ~= nil, p.Name .. " está presa num osso")
	end
	t.eq(onca:GetAttribute("Whole"), #onca:GetDescendants(), "a tela sabe quantas peças esperar")

	-- sem ela: o policial de sempre, no mesmo lugar
	local function plain(why: string, id: string?)
		local cop = GuardBody.Build("Officer_6_2", "Magrela", 1, nil, "Elite", true)
		t.check(cop:GetAttribute("Body") == (id or "Magrela") and cop:GetAttribute("Dress") == "Elite", why)
	end
	t.eq(GuardBody.Build("Officer_6_1", "Lurdinha", 1, nil, "Elite", false):GetAttribute("Body"), "Lurdinha", "o outro continua gente")
	LOOK.On = false
	t.check(not BeastBody.Here(6, 2), "desligada, ninguém é a onça")
	plain("desligada: a Magrela")
	LOOK.On = true
	local gear = store:FindFirstChild(ONCA.Model)
	gear.Parent = nil
	plain("sem o modelo: a Magrela")
	gear.Parent = store
	for _, p in gear:GetChildren() do -- um modelo pela metade
		if string.match(p.Name, "^TailAPele") then
			p.Parent = nil
			plain("faltando um osso: a Magrela")
			p.Parent = gear
		end
	end
	local rig = LOOK.Rig
	LOOK.Rig = nil
	local before = #warnings
	plain("com defeito na conta: a Magrela")
	t.check(#warnings == before + 1 and string.find(warnings[#warnings], "a fera da polícia não montou", 1, true) ~= nil, "e fica escrito no registro do servidor")
	LOOK.Rig = rig
	for name, id in ids do
		Config.Models[name] = id
	end

	---------------------------------------------------------------- o que acende
	local me = Instance.new("Folder")
	local env: any = setmetatable({
		script = { Parent = {} },
		game = { GetService = function(_, name)
			return if name == "Players" then { LocalPlayer = me } else { WaitForChild = function() return { WaitForChild = function(_, k) return k end } end }
		end },
		require = function(name) return t.require(SHARED .. name) end, Color3 = Color3, Enum = Enum,
	}, { __index = _G })
	local Lights = luau.load(fs.readFile(SCREEN .. "CopLights.luau"), { debugName = "CopLights", environment = env })()
	local lit, wear = Lights.Of(onca), onca.Wear
	t.check(lit ~= nil)
	Lights.Set(lit, true, 0)
	t.check(wear.HeadOlho.Material == NEON and wear.HeadIris.Material == NEON and wear.HeadLuz.Material == NEON and wear.HeadPupila.Material == PLAIN, "os olhos e a joia acendem; a pupila não")
	t.check(wear.TorsoSirene.Material == NEON and wear.TorsoGiro.Material == PLAIN, "a coleira-sirene alterna: a vermelha")
	Lights.Set(lit, true, 1)
	t.check(wear.TorsoSirene.Material == PLAIN and wear.TorsoGiro.Material == NEON, "e a azul")
	Lights.Set(lit, false, nil)
	t.check(wear.HeadOlho.Material == PLAIN and wear.TorsoGiro.Material == PLAIN, "perdeu o ladrão: apagada")
	t.eq(Dress.Person(Config, ONCA.Id), nil, "ela não está na ficha da tropa: o rosto e os clipes são os dela")
end
