#!/usr/bin/env python3
"""
Confere o corpo dos seguranças num servidor do Roblox de verdade (Open Cloud, Luau Execution), porque o Lune não tem
o Players:CreateHumanoidModelFromDescription nem o Animator (Task 23).

    python3 avenida/tools/smoke/guards_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/guards_check.py --script   # só imprime o script Luau que seria enviado
    python3 avenida/tools/smoke/guards_check.py --pose <arquivo.json>   # grava como o servidor monta cada segurança (foto)

Monta um script só: os blocos Config.GuardLook, Config.Guards e Config.Animations do Config.luau e o GuardBody.luau
de verdade (com o require trocado), põe um chão bem alto e monta um segurança de cada tipo com GuardBody.Build e
GuardBody.Place, como o Guards faz. Confere: sem erro; Humanoid, HumanoidRootPart e Head (filhos diretos); R15 de
verdade (UpperTorso e juntas) com RigType R15 e HipHeight > 0; a sola do pé (pela extensão das peças) no chão; as
cores do HumanoidDescription e de cada peça; o Animate e o BodyColors fora; o uniforme sem massa, sem colisão, fora
de raycast e de toque, soldado ao membro, acima do chão e do lado certo (distintivo na frente e à esquerda, boia nas
costas...); cada animação de Config.Animations.Guard carrega no
Animator (LoadAnimation sem erro e a duração chega, então o asset existe e é animação) e o SetPose liga e desliga as
faixas; no máximo 40 peças por segurança. A farda nova (parte C, Task 8): as 13 peças do Blender (Config.Models)
carregadas em Models3D e preparadas pelo Models.Prepare de verdade, como no jogo; cada tipo (e o Policial da patrulha) com as
peças da lista Gear dele numa pasta Uniform > <peça>, com o número de peças do modelo, sem a Pivot, na cor do nome, encostando
no membro, escaladas pelo membro de verdade / Config.GuardLook.R15 e sem os pedaços de código que elas cobrem; as letras do
colete (TextLabel com TextKey, o texto em português) coladas na frente do colete do Blender. E a reserva da farda: sem Models3D,
cada tipo com o uniforme feito por código de hoje (o colete preto com as letras na tropa de choque); sem o Radio e com um Quepe
quebrado (sem Pivot) em Models3D, o Policial com o rádio e o boné de código e as outras peças do Blender. Também a reserva: o corpo de blocos (pé no chão) e duas cópias do GuardBody
com a chamada ao Roblox trocada, uma que demora mais que o prazo na primeira vez (sai de blocos; no descanso
SlowRetryAfter o próximo vai direto para os blocos; o R15 que chega tarde é destruído; passado o descanso volta a sair
R15) e uma que dá erro (sai de blocos). Por fim o Guards.Init de verdade (Registry vazio) nas lojas do lugar publicado,
com uma cópia do GuardBody em que o Roblox cede 0,3 s por corpo: o Init volta sem ceder e os 10 seguranças nascem
juntos depois, com atributos e animação tocando pelo laço da IA. A sessão roda a versão PUBLICADA do lugar mas não roda os scripts
dele; a física e a animação não andam (só o carregamento e o estado das faixas são conferidos).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AVENIDA = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import luau_exec  # noqa: E402

SHARED = os.path.join(AVENIDA, "src", "ReplicatedStorage", "Shared")
GAME = os.path.join(AVENIDA, "src", "ServerScriptService", "Game")

KINDS = ("Pasteleiro", "SalvaVidas", "Posto", "Eletronicos", "Joalheria", "Policial")
FLOOR_Y = 700  # bem acima do mapa publicado
FEET_TOL = 0.1  # sola do pé até o chão (studs)
MAX_PARTS = 40
MAX_REACH = 2.6  # peça de uniforme no máximo a tanto do centro do membro em que está soldada (studs)
TOUCH = 0.06  # a caixa de cada peça do Blender encosta na do membro dela (com esta folga, studs): nada flutua
# os pedaços do uniforme feito por código que cada peça do Blender cobre (o COVERS do GuardBody): com a peça, nenhum deles
COVERED = {
    "Quepe": ("CapCrown", "CapBrim", "CapBadge"), "Capacete": ("CapCrown", "CapBrim", "CapBadge"),
    "Distintivo": ("Badge",), "Radio": ("Radio", "Antenna"), "ColetePolicia": ("Vest", "Band", "Badge", "Radio", "Antenna"),
    "ChapeuChef": ("HatBand", "HatTube", "HatPuff"), "Avental": ("Apron", "Button"),
    "Apito": ("Cord", "Lanyard", "Whistle", "WhistleTip"), "Boia": ("RescueTube",), "Oculos": ("Glasses",),
    "Ponto": ("Earpiece", "EarCord"),
}
# sem Models3D: os pedaços de código que cada tipo tem de ter (e os que não pode ter)
LETTERS = {"Eletronicos": "GUARD_VEST_POLICIA", "Joalheria": "GUARD_VEST_FBI"}  # Config.GuardLook.Kinds.*.Letters.Key
FALLBACK = {
    "Posto": (("CapCrown", "Badge", "Radio", "Antenna", "Belt", "Buckle"), ("Vest", "VestLetters")),
    "Eletronicos": (("Vest", "Band", "CapCrown", "Belt", "VestLetters"), ("Badge", "Radio")),
    "Joalheria": (("ShirtFront", "Tie", "TieKnot", "Glasses", "Earpiece", "EarCord"), ("VestLetters",)),
    "Pasteleiro": (("HatPuff", "Button", "Scarf", "Apron"), ()),
    "SalvaVidas": (("Whistle", "Cord", "RescueTube", "VisorBrim"), ()),
}


def gear_ids():
    """{peça: ID} das peças do Blender que algum segurança veste (Config.GuardLook.Kinds.*.Gear), do Config.Models."""
    text = open(os.path.join(SHARED, "Config.luau"), encoding="utf-8").read()
    look = re.search(r"^Config\.GuardLook = \{\n.*?^\}\n", text, re.M | re.S).group(0)
    names = set()
    for m in re.finditer(r"\bGear = \{ ([^}]*) \}", look):
        names |= set(re.findall(r'"(\w+)"', m.group(1)))
    models = dict(re.findall(r"^\t(\w+) = (\d+),$", text.split("Config.Models = {")[1].split("\n}")[0], re.M))
    return {n: int(models.get(n, 0)) for n in sorted(names)}


def inline_shared(name, var=None):
    src = open(os.path.join(SHARED, name + ".luau"), encoding="utf-8").read()
    return f"local {var or name} = (function()\n" + src.replace("export type", "type") + "\nend)()"


def inline_models():
    """O Models.luau de verdade (para o Models.Prepare: pinta cada peça pela cor do nome, como no jogo)."""
    src = open(os.path.join(GAME, "Models.luau"), encoding="utf-8").read()
    for old, new in (("require(ReplicatedStorage.Shared.Config)", "Config"),
                     ("require(ReplicatedStorage.Shared.ModelNames)", "ModelNames"),
                     ("require(ReplicatedStorage.Shared.NatalRules)", "{ Active = function() return false end }")):  # sem a neve
        if old not in src:
            raise SystemExit(f"Models.luau não tem mais {old!r}: atualize o guards_check.py")
        src = src.replace(old, new)
    return "local Models = (function()\n" + src + "\nend)()"


def config_blocks():
    text = open(os.path.join(SHARED, "Config.luau"), encoding="utf-8").read()
    out = ["local Config = {}"]
    for name in ("GuardLook", "Guards", "GuardAI", "Cameras", "Lasers", "Animations"):
        m = re.search(rf"^Config\.{name} = \{{\n.*?^\}}\n", text, re.M | re.S)
        if not m:
            raise SystemExit(f"Config.{name} não achado (precisa ser um bloco de várias linhas)")
        out.append(m.group(0))
    return "\n".join(out)


CALL = "pcall(Players.CreateHumanoidModelFromDescription, Players, desc, Enum.HumanoidRigType.R15)"
# cópias do GuardBody para a reserva: o Roblox demorando só na primeira chamada (cede 0,6 s antes de montar; guarda o
# modelo que chegou tarde em LATE; as próximas são rápidas, para ver o R15 voltar depois do descanso) e o Roblox
# dando erro
SLOW_CALL = ("pcall(function() SLOW_CALLS += 1 local n = SLOW_CALLS if n == 1 then task.wait(0.6) end "
             "local m = Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R15) "
             "if n == 1 then table.insert(LATE, m) end return m end)")
ERROR_CALL = 'pcall(error, "erro de teste do guards_check")'
# cópia em que o Roblox sempre cede 0,3 s (dentro do prazo): o Guards.Init tem de voltar sem esperar por ela
LAGGY_CALL = ("pcall(function() task.wait(0.3) "
              "return Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R15) end)")


def inline_body(var="GuardBody", call=None):
    src = open(os.path.join(GAME, "GuardBody.luau"), encoding="utf-8").read()
    # (o boneco do Blender fica de fora: sem as fichas dele no Config daqui, é o corpo de sempre que nasce, que é o que este check confere)
    for old, new in (("require(ReplicatedStorage.Shared.Config)", "Config"), ("require(ReplicatedStorage.Shared.Strings)", "Strings"),
                     ("require(ReplicatedStorage.Shared.Crew)", "Crew"), ("require(script.Parent.CraftedBody)", "nil :: any"),
                     ("require(script.Parent.BeastBody)", "nil :: any"), ("require(script.Parent.PoliceBody)", "nil :: any")):
        if old not in src:
            raise SystemExit(f"GuardBody.luau não tem mais {old!r}: atualize o guards_check.py")
        src = src.replace(old, new)
    src = src.replace("export type", "type")
    if call:
        if CALL not in src:
            raise SystemExit("GuardBody.luau não chama mais " + CALL + ": atualize o guards_check.py")
        src = src.replace(CALL, call)
    return f"local {var} = (function()\n" + src + "\nend)()"


def inline_pose():
    """Os módulos puros que o GuardBody e o Guards usam: Shared/GuardPose e Shared/Crew."""
    out = []
    for name in ("GuardPose", "Crew"):
        src = open(os.path.join(SHARED, name + ".luau"), encoding="utf-8").read()
        out.append(f"local {name} = (function()\n" + src.replace("--!strict\n", "").replace("export type", "type") + "\nend)()")
    return "\n".join(out)


def inline_guards(body="GuardBody"):
    """O Guards.luau de verdade, com o Registry vazio (sem lojas com alarme, sem remotes) e o Chase de verdade: para ver o
    Init."""
    src = open(os.path.join(GAME, "Guards.luau"), encoding="utf-8").read()
    for old, new in (("require(ReplicatedStorage.Shared.Config)", "Config"),
                     ("require(ReplicatedStorage.Shared.GuardPose)", "GuardPose"), ("require(ReplicatedStorage.Shared.Crew)", "Crew"),
                     ("require(script.Parent.GuardBody)", body),
                     ("require(script.Parent.Registry)", "{}"),
                     ("require(script.Parent.Chase)", "Chase"), ("require(script.Parent.Route)", "Route"),
                     ("GuardBody.Anim?", "any")):
        if old not in src:
            raise SystemExit(f"Guards.luau não tem mais {old!r}: atualize o guards_check.py")
        src = src.replace(old, new)
    chase = open(os.path.join(GAME, "Chase.luau"), encoding="utf-8").read()  # o dono do atributo Chased (parte C, Task 2)
    route = open(os.path.join(GAME, "Route.luau"), encoding="utf-8").read().replace("require(ReplicatedStorage.Shared.Config)", "Config")
    return ("local Chase = (function()\n" + chase + "\nend)()\n"
            "local Route = (function()\n" + route + "\nend)()\n"
            "local GuardsModule = (function()\n" + src + "\nend)()")


# as peças da farda (parte C, Task 7) em ReplicatedStorage.Models3D, como o Models faz no jogo (o guards_check e o --pose)
GEAR_LOAD = """
-- as peças da farda (parte C, Task 7) em Models3D, como o Models faz no jogo: LoadAsset (todas juntas) e o Models.Prepare de
-- verdade (pinta cada peça pela cor do nome). Um Models3D do lugar fica de lado e volta no fim
local InsertService = game:GetService("InsertService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local asideModels = ReplicatedStorage:FindFirstChild("Models3D")
if asideModels then
	asideModels.Name = "Models3D_GuardsCheck"
end
local models3d = Instance.new("Folder")
models3d.Name = "Models3D"
models3d.Parent = ReplicatedStorage
local gearLoad = { errors = {}, want = 0 }
local pendingGear = 0
for name, id in GEAR_IDS do
	gearLoad.want += 1
	pendingGear += 1
	task.spawn(function()
		local ok, res = pcall(InsertService.LoadAsset, InsertService, id)
		if ok then
			local inner = res
			local kids = res:GetChildren()
			if #kids == 1 and kids[1]:IsA("Model") then
				inner = kids[1]
				inner.Parent = nil
				res:Destroy()
			end
			inner.Name = name
			local okPrep, errPrep = pcall(Models.Prepare, inner)
			if not okPrep then
				gearLoad.errors[name] = tostring(errPrep)
			end
			inner.Parent = models3d
		else
			gearLoad.errors[name] = tostring(res)
		end
		pendingGear -= 1
	end)
end
local tGear = os.clock()
while pendingGear > 0 and os.clock() - tGear < 40 do
	task.wait(0.1)
end
gearLoad.got = #models3d:GetChildren()
gearLoad.seconds = os.clock() - tGear
"""


def build_script():
    kinds = ", ".join(f'"{k}"' for k in KINDS)
    ids = ", ".join(f"{n} = {i}" for n, i in gear_ids().items())
    covered = ", ".join(f"{n} = {{ " + ", ".join(f'"{c}"' for c in codes) + " }" for n, codes in COVERED.items())
    fallback = ", ".join(f'"{k}"' for k in FALLBACK)
    return "\n".join([config_blocks(), inline_shared("Strings"), inline_shared("ModelNames"), inline_models(),
                      f"local GEAR_IDS = {{ {ids} }}\nlocal COVERED = {{ {covered} }}\nlocal FALLBACK_KINDS = {{ {fallback} }}",
                      GEAR_LOAD, "local LATE = {}\nlocal SLOW_CALLS = 0", inline_pose(), inline_body(), inline_body("LaggyBody", LAGGY_CALL), inline_guards("LaggyBody"), inline_body("SlowBody", SLOW_CALL),
                      inline_body("BrokenBody", ERROR_CALL), f"""
local HttpService = game:GetService("HttpService")
local KINDS = {{ {kinds} }}
local FLOOR_Y = {FLOOR_Y}
local BODY = {{
	HumanoidRootPart = true, Head = true, UpperTorso = true, LowerTorso = true,
	LeftUpperArm = true, LeftLowerArm = true, LeftHand = true, RightUpperArm = true, RightLowerArm = true, RightHand = true,
	LeftUpperLeg = true, LeftLowerLeg = true, LeftFoot = true, RightUpperLeg = true, RightLowerLeg = true, RightFoot = true,
}}
-- de que lado do membro cada peça fica, olhando para onde o segurança olha (frente, costas, esquerda, direita dele)
local FRONT = {{
	Badge = true, Radio = true, Buckle = true, CapBrim = true, CapBadge = true, Button = true, ScarfKnot = true,
	Apron = true, Lanyard = true, Whistle = true, WhistleTip = true, VisorBrim = true, ShirtFront = true, Tie = true,
	TieKnot = true, Glasses = true,
}}
-- as peças do Blender: <peça>/<rótulo do nome> (o membro delas: o cassetete, na mão, não tem lado)
for _, key in {{ "Quepe/Distintivo", "Quepe/Cordao", "Capacete/Viseira", "Oculos/Lente", "Distintivo/Escudo",
	"Distintivo/Miolo", "Radio/Radio", "Radio/Grade", "Radio/Luz", "Radio/Antena", "Avental/Pastel", "Apito/Apito",
	"ColetePolicia/Bolso", "VestLetters" }} do
	FRONT[key] = true
end
local BACK = {{ RescueTube = true, ["Boia/Boia"] = true }}
local LEFT = {{ Badge = true, ["Distintivo/Escudo"] = true, ["Distintivo/Miolo"] = true }}
local RIGHT = {{ Radio = true, Antenna = true, Earpiece = true, ["Radio/Radio"] = true, ["Radio/Grade"] = true,
	["Radio/Luz"] = true, ["Radio/Antena"] = true, ["Ponto/Fone"] = true }}
local function rgb(c) return Color3.fromRGB(c[1], c[2], c[3]) end
local function same(a, b) return math.abs(a.R - b.R) + math.abs(a.G - b.G) + math.abs(a.B - b.B) < 0.02 end
local function minY(p)
	local cf, s = p.CFrame, p.Size
	return p.Position.Y - (math.abs(cf.RightVector.Y) * s.X + math.abs(cf.UpVector.Y) * s.Y + math.abs(cf.LookVector.Y) * s.Z) / 2
end
local function maxY(p)
	local cf, s = p.CFrame, p.Size
	return p.Position.Y + (math.abs(cf.RightVector.Y) * s.X + math.abs(cf.UpVector.Y) * s.Y + math.abs(cf.LookVector.Y) * s.Z) / 2
end

local floor = Instance.new("Part")
floor.Name = "GuardsCheckFloor"
floor.Anchored = true
floor.Size = Vector3.new(80, 1, 30)
floor.CFrame = CFrame.new(0, FLOOR_Y - 0.5, 0)
floor.Parent = workspace


local function measure(model, kind, index)
	local r = {{ kind = kind }}
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local root = model:FindFirstChild("HumanoidRootPart")
	local head = model:FindFirstChild("Head")
	r.humanoid = humanoid ~= nil and humanoid.Parent == model
	r.root = root ~= nil and root:IsA("BasePart") and model.PrimaryPart == root
	r.head = head ~= nil and head:IsA("BasePart")
	r.rig = humanoid and humanoid.RigType.Name or false
	r.hip = humanoid and humanoid.HipHeight or 0
	r.upperTorso = model:FindFirstChild("UpperTorso") ~= nil
	local joints = 0
	for _, d in model:GetDescendants() do
		if d:IsA("Motor6D") or d:IsA("AnimationConstraint") then
			joints += 1
		end
	end
	r.joints = joints
	r.animator = humanoid ~= nil and humanoid:FindFirstChildOfClass("Animator") ~= nil
	r.animate = model:FindFirstChild("Animate") ~= nil
	r.bodyColors = model:FindFirstChildOfClass("BodyColors") ~= nil
	r.rootTransparency = root and root.Transparency or -1
	r.rootY = root and root.Position.Y - FLOOR_Y or 0
	r.rootHalf = root and root.Size.Y / 2 or 0
	-- sola do pé e o corpo inteiro
	local feet, bodyBottom, top = math.huge, math.huge, -math.huge
	local parts, cosmetics, bad = 0, 0, {{}}
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") then
			parts += 1
			top = math.max(top, maxY(p))
			if BODY[p.Name] and p.Parent == model then
				if p.Name ~= "HumanoidRootPart" then
					bodyBottom = math.min(bodyBottom, minY(p))
				end
				if p.Name == "LeftFoot" or p.Name == "RightFoot" then
					feet = math.min(feet, minY(p))
				end
			elseif r.upperTorso then
				cosmetics += 1
				-- a peça do Blender (pasta Uniform > <peça>): o lado pelo rótulo do nome, <peça>/<rótulo>
				local key, gear = p.Name, nil
				if p.Parent and p.Parent:IsA("Model") and p.Parent ~= model and p.Parent.Parent and p.Parent.Parent.Name == "Uniform" then
					gear = p.Parent.Name
					key = gear .. "/" .. (string.match(p.Name, "^([^_]+)_") or p.Name)
				end
				local weld = p:FindFirstChildWhichIsA("JointInstance")
				local limb = weld and weld.Part0
				local problems = {{}}
				if not p.Massless then table.insert(problems, "massa") end
				if p.CanCollide then table.insert(problems, "colide") end
				if p.CanQuery then table.insert(problems, "raycast") end
				if p.CanTouch then table.insert(problems, "toque") end
				if p.Anchored then table.insert(problems, "ancorada") end
				if not (limb and BODY[limb.Name] and weld.Part1 == p) then
					table.insert(problems, "sem solda num membro")
				elseif (p.Position - limb.Position).Magnitude > {MAX_REACH} then
					table.insert(problems, string.format("longe do membro (%.2f)", (p.Position - limb.Position).Magnitude))
				else
					local rel = p.Position - limb.Position
					local ahead, side = rel:Dot(root.CFrame.LookVector), rel:Dot(root.CFrame.RightVector)
					if FRONT[key] and ahead <= 0.3 then table.insert(problems, "devia estar na frente") end
					if BACK[key] and ahead >= -0.3 then table.insert(problems, "devia estar nas costas") end
					if LEFT[key] and side >= -0.2 then table.insert(problems, "devia estar à esquerda dele") end
					if RIGHT[key] and side <= 0.2 then table.insert(problems, "devia estar à direita dele") end
				end
				if p.Name == "Pivot" then table.insert(problems, "a Pivot do modelo apareceu") end
				local hex = if gear then ModelNames.Parse(p.Name) else nil
				if hex and string.upper(p.Color:ToHex()) ~= hex then table.insert(problems, "cor " .. p.Color:ToHex()) end
				if p.AssemblyRootPart ~= root then table.insert(problems, "fora do conjunto da raiz") end
				if minY(p) < FLOOR_Y - 0.05 then table.insert(problems, "abaixo do chão") end
				if #problems > 0 then
					table.insert(bad, key .. ": " .. table.concat(problems, ", "))
				end
			end
		end
	end
	r.parts, r.cosmetics, r.bad = parts, cosmetics, bad
	r.feet = if feet < math.huge then feet - FLOOR_Y else false
	r.bodyBottom = if bodyBottom < math.huge then bodyBottom - FLOOR_Y else false
	r.top = top - FLOOR_Y
	-- cores: as do HumanoidDescription por tipo e as de cada peça
	local look = Config.GuardLook.Kinds[kind]
	local skin = GuardBody.Skin(index)
	local colors = {{}}
	if r.upperTorso then
		local desc = humanoid:FindFirstChildOfClass("HumanoidDescription")
		colors.descTorso = desc ~= nil and same(desc.TorsoColor, rgb(look.Shirt))
		colors.descLegs = desc ~= nil and same(desc.LeftLegColor, rgb(look.Pants))
		colors.descHead = desc ~= nil and same(desc.HeadColor, skin)
		colors.head = same(model.Head.Color, skin)
		local hands = if look.Gloves then rgb(look.Gloves) else skin
		colors.hands = same(model.LeftHand.Color, hands) and same(model.RightHand.Color, hands)
		colors.torso = same(model.UpperTorso.Color, rgb(look.Shirt))
		colors.upperArm = same(model.LeftUpperArm.Color, rgb(look.Shirt))
		colors.forearm = same(model.LeftLowerArm.Color, if look.ShortSleeves then skin else rgb(look.Shirt))
		colors.thigh = same(model.LeftUpperLeg.Color, rgb(look.Pants))
		colors.shin = same(model.LeftLowerLeg.Color, if look.Shorts then skin else rgb(look.Pants))
		colors.foot = same(model.LeftFoot.Color, if look.Barefoot then skin else rgb(Config.GuardLook.Shoes))
		colors.hip = same(model.LowerTorso.Color, rgb(look.Pants))
	end
	r.colors = colors
	-- a farda nova: cada peça do Blender da lista Gear que está em Models3D, e as letras do colete
	local uniform = model:FindFirstChild("Uniform")
	r.gear = {{}}
	for _, name in if r.upperTorso and look.Gear then look.Gear else {{}} do
		local template = models3d:FindFirstChild(name)
		local group = uniform and uniform:FindFirstChild(name)
		local g = {{ name = name, loaded = template ~= nil, worn = group ~= nil and group:IsA("Model") }}
		if template and g.worn then
			local row = Config.GuardLook.Gear[name]
			local limb = model:FindFirstChild(row.Part)
			local ref = Config.GuardLook.R15[row.Part]
			local k = limb.Size / Vector3.new(ref[1], ref[2], ref[3])
			local want, got, scale = 0, 0, 0
			for _, d in template:GetDescendants() do
				if d:IsA("BasePart") and d.Name ~= "Pivot" then want += 1 end
			end
			local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
			for _, p in group:GetChildren() do
				if p:IsA("BasePart") then
					got += 1
					local t = template:FindFirstChild(p.Name, true)
					scale = math.max(scale, if t then (p.Size / t.Size - k).Magnitude else math.huge)
					for _, c in {{ Vector3.new(-1, -1, -1), Vector3.new(-1, -1, 1), Vector3.new(-1, 1, -1), Vector3.new(-1, 1, 1),
						Vector3.new(1, -1, -1), Vector3.new(1, -1, 1), Vector3.new(1, 1, -1), Vector3.new(1, 1, 1) }} do
						local q = limb.CFrame:PointToObjectSpace(p.CFrame:PointToWorldSpace(p.Size * c / 2))
						lo, hi = lo:Min(q), hi:Max(q)
					end
				end
			end
			local half = limb.Size / 2 + Vector3.one * {TOUCH}
			g.touches = lo.X <= half.X and hi.X >= -half.X and lo.Y <= half.Y and hi.Y >= -half.Y and lo.Z <= half.Z and hi.Z >= -half.Z
			g.parts, g.want, g.scale, g.k = got, want, scale, {{ limb.Size.X / ref[1], limb.Size.Y / ref[2], limb.Size.Z / ref[3] }}
			g.leftover = {{}}
			for _, code in COVERED[name] or {{}} do
				local c = uniform:FindFirstChild(code)
				if c and c:IsA("BasePart") then table.insert(g.leftover, code) end
			end
		end
		table.insert(r.gear, g)
	end
	if r.upperTorso and look.Letters then
		local plate = model:FindFirstChild("VestLetters", true)
		local L = {{ present = plate ~= nil, want = Strings.pt[look.Letters.Key] }}
		if plate then
			local gui = plate:FindFirstChildOfClass("SurfaceGui")
			local label = gui and gui:FindFirstChildOfClass("TextLabel")
			local weld = plate:FindFirstChildWhichIsA("JointInstance")
			local torso = model.UpperTorso
			L.key = label and label:GetAttribute("TextKey") or false
			L.text = label and label.Text or false
			L.face = gui and gui.Face.Name or false
			L.torso = weld ~= nil and weld.Part0 == torso
			L.invisible = plate.Transparency == 1
			-- a face de trás da placa (frente = -Z) e a frente do colete (o do Blender, a peça Colete_*; senão o Vest de código)
			local back = torso.CFrame:PointToObjectSpace(plate.Position).Z + plate.Size.Z / 2
			local vest = nil
			for _, name in {{ "ColetePolicia", "ColeteFBI" }} do
				local g = uniform:FindFirstChild(name)
				for _, p in if g then g:GetChildren() else {{}} do
					if p:IsA("BasePart") and string.sub(p.Name, 1, 7) == "Colete_" then vest = p end
				end
			end
			vest = vest or uniform:FindFirstChild("Vest")
			L.gap = if vest then back - (torso.CFrame:PointToObjectSpace(vest.Position).Z - vest.Size.Z / 2) else false
		end
		r.letters = L
	end
	return r
end

local out = {{ kinds = {{}}, blocks = false }}
local models = {{}}
for i, kind in KINDS do
	local t0 = os.clock()
	local ok, model = pcall(GuardBody.Build, "Check_" .. kind, kind, i)
	local ms = (os.clock() - t0) * 1000
	if not ok then
		table.insert(out.kinds, {{ kind = kind, error = tostring(model) }})
	else
		local placed, err = pcall(GuardBody.Place, model, CFrame.new((i - 3) * 12, FLOOR_Y, 0))
		model.Parent = workspace
		local r = measure(model, kind, i)
		r.ms = ms
		r.placeError = if placed then false else tostring(err)
		models[kind] = model
		table.insert(out.kinds, r)
	end
end
task.wait(0.5)
for _, r in out.kinds do
	local model = models[r.kind]
	if model then
		local again = measure(model, r.kind, table.find(KINDS, r.kind))
		r.feetLater = again.feet
		-- animações: LoadAnimation sem erro e a duração chega (o asset carregou e é animação)
		local okAnim, anim = pcall(GuardBody.LoadAnim, model)
		local tracks = {{}}
		if okAnim and anim then
			local t0 = os.clock()
			for pose, track in anim.tracks do
				while track.Length == 0 and os.clock() - t0 < 10 do
					task.wait(0.1)
				end
				tracks[pose] = {{ length = track.Length, looped = track.Looped, id = track.Animation.AnimationId }}
			end
			local okPose, errPose = pcall(function()
				GuardBody.SetPose(anim, "Walk", 1.1)
				local walking = anim.tracks.Walk.IsPlaying and not anim.tracks.Idle.IsPlaying
				GuardBody.SetPose(anim, "Run", 1.2)
				local running = anim.tracks.Run.IsPlaying and anim.pose == "Run"
				GuardBody.SetPose(anim, "Run", 0.9)
				local adjusted = math.abs(anim.rate - 0.9) < 1e-6
				GuardBody.SetPose(anim, nil, 1)
				task.wait(0.4)
				local stopped = not (anim.tracks.Idle.IsPlaying or anim.tracks.Walk.IsPlaying or anim.tracks.Run.IsPlaying)
				return walking and running and adjusted and stopped
			end)
			r.setPose = okPose and errPose == true or tostring(errPose)
		else
			r.animError = if okAnim then "sem Animator" else tostring(anim)
		end
		r.tracks = tracks
	end
end
for _, model in models do
	model:Destroy()
end

-- a reserva da farda: sem Models3D (nenhuma peça do Blender chegou), a roupa feita por código de hoje
local function codeNames(model)
	local r = {{ names = {{}}, groups = {{}}, upperTorso = model:FindFirstChild("UpperTorso") ~= nil }}
	local uniform = model:FindFirstChild("Uniform")
	for _, c in if uniform then uniform:GetChildren() else {{}} do
		if c:IsA("BasePart") then
			r.names[c.Name] = true
			if c.Name == "Vest" then r.vest = string.upper(c.Color:ToHex()) end
		elseif c:IsA("Model") then
			table.insert(r.groups, c.Name)
		end
	end
	local plate = model:FindFirstChild("VestLetters", true)
	local label = plate and plate:FindFirstChildWhichIsA("TextLabel", true)
	r.letters = label and label:GetAttribute("TextKey") or false
	return r
end
out.fallback = {{}}
models3d.Parent = nil
for i, kind in FALLBACK_KINDS do
	local ok, model = pcall(GuardBody.Build, "Check_Fallback_" .. kind, kind, i)
	local r = if ok then codeNames(model) else {{ error = tostring(model) }}
	r.kind = kind
	r.wantVest = Config.GuardLook.Kinds[kind].Vest and string.upper(rgb(Config.GuardLook.Kinds[kind].Vest):ToHex()) or false
	if ok then model:Destroy() end
	table.insert(out.fallback, r)
end
models3d.Parent = ReplicatedStorage
-- parcial: o Radio não chegou e o Quepe veio quebrado (sem a Pivot): o Policial fica com o rádio e o boné de código
local radio, quepe = models3d:FindFirstChild("Radio"), models3d:FindFirstChild("Quepe")
if radio then radio.Parent = nil end
if quepe then quepe.Parent = nil end
local brokenQuepe = Instance.new("Model")
brokenQuepe.Name = "Quepe"
local junk = Instance.new("Part")
junk.Name = "Copa_1E2C5C"
junk.Parent = brokenQuepe
brokenQuepe.Parent = models3d
do
	local ok, model = pcall(GuardBody.Build, "Check_Partial", "Policial", 1)
	out.partial = if ok then codeNames(model) else {{ error = tostring(model) }}
	if ok then model:Destroy() end
end
brokenQuepe:Destroy()
if radio then radio.Parent = models3d end
if quepe then quepe.Parent = models3d end

-- Guards.Init de verdade nas lojas do lugar publicado, com o Roblox cedendo 0,3 s por corpo (LaggyBody): o Init volta
-- na hora (não cede), os corpos nascem depois e juntos (cada um na sua thread, não um atrás do outro)
local posts = 0
local shopsFolder = workspace:FindFirstChild("Shops")
if shopsFolder then
	for _, shop in shopsFolder:GetChildren() do
		local folder = shop:FindFirstChild("GuardPosts")
		for _, post in if folder then folder:GetChildren() else {{}} do
			if post:IsA("BasePart") and type(post:GetAttribute("Kind")) == "string" then
				posts += 1
			end
		end
	end
end
local co = coroutine.create(GuardsModule.Init)
local okInit, errInit = coroutine.resume(co)
out.init = {{ ok = okInit, err = if okInit then false else tostring(errInit), returned = coroutine.status(co) == "dead", posts = posts }}
local guardsFolder = workspace:FindFirstChild("Guards")
local countNow = 0
if guardsFolder then
	for _, m in guardsFolder:GetChildren() do
		if m:GetAttribute("IsGuard") == true then countNow += 1 end
	end
end
local function countGuards()
	local n = 0
	for _, m in if guardsFolder then guardsFolder:GetChildren() else {{}} do
		if m:GetAttribute("IsGuard") == true then n += 1 end
	end
	return n
end
local tInit = os.clock()
while countGuards() < posts and os.clock() - tInit < 6 do
	task.wait(0.05)
end
out.init.allAfter = os.clock() - tInit
task.wait(0.6) -- alguns passos do laço da IA
local spawned, r15, animated, attrs = 0, 0, 0, 0
if guardsFolder then
	for _, m in guardsFolder:GetChildren() do
		if m:GetAttribute("IsGuard") == true then
			spawned += 1
			if m:FindFirstChild("UpperTorso") then r15 += 1 end
			local animator = m:FindFirstChildOfClass("Humanoid") and m:FindFirstChildOfClass("Humanoid"):FindFirstChildOfClass("Animator")
			if animator and #animator:GetPlayingAnimationTracks() > 0 then animated += 1 end
			if type(m:GetAttribute("Health")) == "number" and m:GetAttribute("Knocked") == false and type(m:GetAttribute("ShopId")) == "string" then
				attrs += 1
			end
		end
	end
end
out.init.spawned, out.init.r15, out.init.animated, out.init.attrs = spawned, r15, animated, attrs
out.init.folder = guardsFolder ~= nil
out.init.countNow = countNow

-- reserva: o corpo de blocos antigo (sem juntas, sem animação), pé no chão
local okBlocks, blocks = pcall(GuardBody.BuildBlocks, "Check_Blocks", "Posto", 1)
if okBlocks then
	GuardBody.Place(blocks, CFrame.new(40, FLOOR_Y, 10))
	blocks.Parent = workspace
	local r = measure(blocks, "Posto", 1)
	local feet = math.huge
	for _, name in {{ "Left Leg", "Right Leg" }} do
		feet = math.min(feet, minY(blocks[name]))
	end
	out.blocks = {{ parts = r.parts, hip = r.hip, head = r.head, root = r.root, humanoid = r.humanoid, feet = feet - FLOOR_Y }}
	blocks:Destroy()
else
	out.blocks = {{ error = tostring(blocks) }}
end

-- reserva quando o Roblox demora (cópia que cede 0,6 s na 1ª chamada, prazo 0,3 s, descanso 1 s) ou dá erro (cópia que
-- falha)
local function attempt(body, label)
	local t0 = os.clock()
	local ok, model = pcall(body.Build, "Check_" .. label, "Posto", 1)
	local r = {{ ms = (os.clock() - t0) * 1000 }}
	if ok then
		r.upperTorso = model:FindFirstChild("UpperTorso") ~= nil
		r.root = model:FindFirstChild("HumanoidRootPart") ~= nil and model:FindFirstChild("Head") ~= nil
		model:Destroy()
	else
		r.error = tostring(model)
	end
	return r
end
Config.GuardLook.BuildTimeout = 0.3
Config.GuardLook.SlowRetryAfter = 1
out.slow = attempt(SlowBody, "Slow")
out.slowAgain = attempt(SlowBody, "SlowAgain") -- no descanso vai direto para os blocos (nem chama o Roblox)
task.wait(0.8) -- o modelo que chegou tarde
out.lateCount = #LATE
out.lateDestroyed = #LATE > 0 and not pcall(function()
	LATE[1].Parent = workspace -- um modelo destruído não aceita Parent
end)
out.callsDuringCooldown = SLOW_CALLS
task.wait(0.5) -- passou o descanso (1 s depois da demora): tenta o R15 de novo
out.retry = attempt(SlowBody, "Retry")
out.callsAfter = SLOW_CALLS
Config.GuardLook.BuildTimeout = 5
Config.GuardLook.SlowRetryAfter = 60
out.broken = attempt(BrokenBody, "Broken")
out.brokenAgain = attempt(BrokenBody, "BrokenAgain")
floor:Destroy()
models3d:Destroy()
if asideModels then
	asideModels.Name = "Models3D"
end
out.gearLoad = gearLoad
return HttpService:JSONEncode(out)
"""])


def pose_script():
    """O script do --pose: monta cada tipo de KINDS com o GuardBody de verdade e as peças do Blender em Models3D (e, sem
    Models3D, os cinco de loja com a roupa de código) e devolve cada peça (membro, pedaço de código ou peça do Blender) no
    frame do chão do segurança, mais a Pivot e a escala de cada peça do Blender: a foto 43_seguranca
    (avenida/tools/preview/folhas_fase3.py) refaz os seguranças no Blender com estes números, como o servidor os monta."""
    kinds = ", ".join(f'"{k}"' for k in KINDS)
    fallback = ", ".join(f'"{k}"' for k in FALLBACK)
    return "\n".join([config_blocks(), inline_shared("Strings"), inline_shared("ModelNames"), inline_models(),
                      "local GEAR_IDS = { " + ", ".join(f"{n} = {i}" for n, i in gear_ids().items()) + " }",
                      GEAR_LOAD, inline_pose(), inline_body(), f"""
local HttpService = game:GetService("HttpService")
local FLOOR_Y = {FLOOR_Y}
local function v3(v) return {{ v.X, v.Y, v.Z }} end
local function frame(cf) return {{ cf:GetComponents() }} end
local function dump(model, x)
	model:PivotTo(CFrame.new(x, FLOOR_Y, 0))
	local placed = pcall(GuardBody.Place, model, CFrame.new(x, FLOOR_Y, 0))
	model.Parent = workspace
	local floor = CFrame.new(x, FLOOR_Y, 0)
	local out = {{ placed = placed, parts = {{}}, gear = {{}}, r15 = model:FindFirstChild("UpperTorso") ~= nil }}
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") and p.Name ~= "HumanoidRootPart" then
			local group = p.Parent
			local row = {{
				name = p.Name, class = p.ClassName, size = v3(p.Size), cf = frame(floor:ToObjectSpace(p.CFrame)),
				color = p.Color:ToHex(), material = p.Material.Name, alpha = p.Transparency,
				shape = if p:IsA("Part") then p.Shape.Name else false,
				gear = if group and group:IsA("Model") and group ~= model then group.Name else false,
			}}
			local label = p:FindFirstChildWhichIsA("TextLabel", true)
			if label then
				row.text = {{ key = label:GetAttribute("TextKey"), pt = label.Text, color = label.TextColor3:ToHex() }}
			end
			table.insert(out.parts, row)
		end
	end
	local uniform = model:FindFirstChild("Uniform")
	for _, g in if uniform then uniform:GetChildren() else {{}} do
		if g:IsA("Model") then
			local gearRow = Config.GuardLook.Gear[g.Name]
			local limb = model:FindFirstChild(gearRow.Part)
			local ref = Config.GuardLook.R15[gearRow.Part]
			out.gear[g.Name] = {{ pivot = frame(floor:ToObjectSpace(g.WorldPivot)), k = v3(limb.Size / Vector3.new(ref[1], ref[2], ref[3])) }}
		end
	end
	local head = model:FindFirstChild("Head")
	out.face = head and (head:FindFirstChildWhichIsA("Decal") ~= nil or (head:IsA("MeshPart") and head.TextureID ~= "")) or false
	model:Destroy()
	return out
end
local result = {{ kinds = {{}}, fallback = {{}}, gearLoad = gearLoad }}
for i, kind in {{ {kinds} }} do
	local ok, model = pcall(GuardBody.Build, "Pose_" .. kind, kind, i)
	result.kinds[kind] = if ok then dump(model, i * 12) else {{ error = tostring(model) }}
end
models3d.Parent = nil
for i, kind in {{ {fallback} }} do
	local ok, model = pcall(GuardBody.Build, "Pose_Fallback_" .. kind, kind, i)
	result.fallback[kind] = if ok then dump(model, -i * 12) else {{ error = tostring(model) }}
end
models3d:Destroy()
if asideModels then
	asideModels.Name = "Models3D"
end
return HttpService:JSONEncode(result)
"""])


def check(result):
    """Confere as medidas; devolve (linhas do relatório, número de falhas)."""
    lines, bad = [], 0

    def row(ok, text):
        nonlocal bad
        bad += 0 if ok else 1
        lines.append(("ok    " if ok else "FALHA ") + text)

    anim_ids = {}
    text = open(os.path.join(SHARED, "Config.luau"), encoding="utf-8").read()
    for pose in ("Idle", "Walk", "Run"):
        anim_ids[pose] = re.search(rf'\t\t{pose} = "(rbxassetid://\d+)"', text).group(1)
    for r in result["kinds"]:
        kind = r["kind"]
        if "error" in r:
            row(False, f"{kind}: erro ao montar: {r['error']}")
            continue
        row(not r["placeError"], f"{kind}: montou em {r['ms']:.0f} ms, sem erro")
        row(r["humanoid"] and r["root"] and r["head"], f"{kind}: Humanoid, HumanoidRootPart (PrimaryPart) e Head no modelo")
        row(r["upperTorso"] and r["joints"] >= 15 and r["rig"] == "R15",
            f"{kind}: R15 de verdade (UpperTorso, {r['joints']} juntas, RigType {r['rig']})")
        row(r["hip"] > 0, f"{kind}: HipHeight {r['hip']:.3f} > 0 (a do boneco)")
        feet, later = r["feet"], r["feetLater"]
        ok_feet = feet is not False and abs(feet) <= FEET_TOL and later is not False and abs(later) <= FEET_TOL
        row(ok_feet, f"{kind}: sola do pé no chão ({feet:+.3f} ao pôr, {later:+.3f} depois; raiz a {r['rootY']:.3f} = "
                     f"HipHeight + {r['rootHalf']:.1f}); corpo de {r['bodyBottom']:+.3f} a {r['top']:.2f}")
        row(r["animator"] and not r["animate"] and not r["bodyColors"], f"{kind}: Animator sim, Animate e BodyColors fora")
        row(r["rootTransparency"] == 1, f"{kind}: raiz invisível")
        colors = r["colors"]
        wrong = [k for k, v in colors.items() if not v]
        row(colors and not wrong, f"{kind}: cores do HumanoidDescription e das peças certas" + (f" (erradas: {wrong})" if wrong else ""))
        row(r["cosmetics"] >= 4 and not r["bad"],
            f"{kind}: {r['cosmetics']} peças de uniforme sem massa/colisão/raycast/toque, soldadas, acima do chão, do lado certo"
            + (f": {r['bad']}" if r["bad"] else ""))
        row(r["parts"] <= MAX_PARTS, f"{kind}: {r['parts']} peças (máx. {MAX_PARTS})")
        tracks = r.get("tracks") or {}
        for pose, want in anim_ids.items():
            t = tracks.get(pose)
            ok = t is not None and t["length"] > 0 and t["looped"] and t["id"] == want
            row(ok, f"{kind}: animação {pose} {want} carrega"
                    + (f" ({t['length']:.2f} s, em laço)" if t else f" ({r.get('animError', 'sem faixa')})"))
        row(r.get("setPose") is True, f"{kind}: SetPose liga Walk/Run, acerta a velocidade e desliga tudo ({r.get('setPose')})")
        for g in r.get("gear") or []:
            name = g["name"]
            if not g["loaded"]:
                row(False, f"{kind}: {name} não chegou em Models3D (veja a linha das peças da farda)")
                continue
            k = "x".join(f"{v:.2f}" for v in g.get("k") or [])
            left = g.get("leftover") or []
            ok = (g["worn"] and g.get("parts") == g.get("want") and g.get("touches") is True and g.get("scale", 9) < 0.01
                  and not left)
            row(ok, f"{kind}: {name} do Blender em Uniform > {name}, {g.get('parts')} de {g.get('want')} peças, encostada no "
                    f"membro e escalada por ele ({k}; erro {g.get('scale', 9):.4f})"
                    + (f", sem o código que cobre ({len(COVERED.get(name, ()))})" if not left else f"; código sobrando: {left}"))
        L = r.get("letters")
        if L is not None:
            ok = (L["present"] and L.get("key") == LETTERS[kind] and L.get("text") == L["want"] and L.get("face") == "Front"
                  and L.get("torso") and L.get("invisible") and L.get("gap") is not False and abs(L.get("gap") or 9) <= 0.02)
            row(ok, f"{kind}: letras {L.get('text')!r} (TextKey {L.get('key')}) numa placa invisível soldada no tronco, colada "
                    f"na frente do colete ({(L.get('gap') or 0):+.3f})")
    blocks = result["blocks"]
    if "error" in blocks:
        row(False, f"corpo de blocos: erro {blocks['error']}")
    else:
        row(blocks["humanoid"] and blocks["root"] and blocks["head"] and abs(blocks["feet"]) <= FEET_TOL and blocks["parts"] <= MAX_PARTS,
            f"corpo de blocos (reserva): pé a {blocks['feet']:+.3f} do chão, HipHeight {blocks['hip']:.2f}, {blocks['parts']} peças")
    load = result["gearLoad"]
    row(load["got"] == load["want"] and not load["errors"],
        f"as {load['want']} peças da farda carregaram em Models3D (LoadAsset e Models.Prepare) em {load['seconds']:.1f} s"
        + (f": {load['errors']}" if load["errors"] else ""))
    for r in result["fallback"]:
        kind = r["kind"]
        if "error" in r:
            row(False, f"sem Models3D, {kind}: erro ao montar: {r['error']}")
            continue
        need, never = FALLBACK[kind]
        missing = [n for n in need if n not in r["names"]]
        extra = [n for n in never if n in r["names"]]
        ok = (r["upperTorso"] and not r["groups"] and not missing and not extra
              and (r.get("vest") == r["wantVest"] if "Vest" in need else True)
              and (r["letters"] == LETTERS[kind] if "VestLetters" in need else not r["letters"]))
        row(ok, f"sem Models3D, {kind}: a roupa feita por código de hoje ({', '.join(need)}"
                + (f"; colete {r.get('vest')}, letras {r['letters']}" if "Vest" in need else "") + ")"
                + (f"; faltam {missing}" if missing else "") + (f"; sobram {extra}" if extra else "")
                + (f"; peças do Blender {r['groups']}" if r["groups"] else ""))
    pa = result["partial"]
    ok = ("error" not in pa and pa["upperTorso"] and sorted(pa["groups"]) == ["Cassetete", "Distintivo"]
          and all(n in pa["names"] for n in ("CapCrown", "Radio", "Antenna")) and "Badge" not in pa["names"])
    row(ok, "Policial sem o Radio e com um Quepe quebrado (sem Pivot) em Models3D: rádio e boné de código, Distintivo e "
            f"Cassetete do Blender ({pa.get('groups', pa.get('error'))})")
    init = result["init"]
    row(init["ok"] and init["returned"], f"Guards.Init volta na hora, sem ceder ({init['err'] or 'sem erro'})")
    if init["posts"] == 0:
        lines.append("info  o lugar publicado não tem Shops/GuardPosts: os corpos do Init não foram conferidos")
    else:
        row(init["countNow"] == 0, f"Guards.Init: nenhum corpo pronto quando o Init volta ({init['countNow']}): nascem depois")
        row(init["spawned"] == init["posts"] and init["r15"] == init["posts"] and init["attrs"] == init["posts"]
            and init["allAfter"] < 1.5,
            f"Guards.Init: {init['spawned']} de {init['posts']} seguranças nasceram, todos em {init['allAfter']:.2f} s "
            f"(juntos: um atrás do outro levaria {0.3 * init['posts']:.1f} s; R15 {init['r15']}, atributos {init['attrs']})")
        row(init["animated"] == init["posts"], f"Guards.Init: o laço da IA já toca animação em {init['animated']} de {init['posts']}")

    def blocks_ok(r):
        return "error" not in r and not r["upperTorso"] and r["root"]

    slow, again = result["slow"], result["slowAgain"]
    row(blocks_ok(slow) and 250 <= slow["ms"] <= 1500,
        f"Roblox demorando (cede 0,6 s, prazo 0,3 s): saiu de blocos em {slow['ms']:.0f} ms" + (f" ({slow.get('error')})" if "error" in slow else ""))
    row(blocks_ok(again) and again["ms"] < 50 and result["callsDuringCooldown"] == 1,
        f"no descanso depois da demora, o próximo vai direto para os blocos ({again['ms']:.0f} ms, "
        f"{result['callsDuringCooldown']} chamada ao Roblox)")
    row(result["lateCount"] == 1 and result["lateDestroyed"], f"o R15 que chegou tarde foi destruído ({result['lateCount']} chegou)")
    retry = result["retry"]
    row("error" not in retry and retry["upperTorso"] and result["callsAfter"] == 2,
        f"passado o descanso, tenta o R15 de novo e volta a sair R15 ({retry.get('ms', 0):.0f} ms)")
    broken, broken2 = result["broken"], result["brokenAgain"]
    row(blocks_ok(broken) and blocks_ok(broken2), "Roblox dando erro: saiu de blocos (e o próximo tenta de novo, também blocos)")
    return lines, bad


def main():
    if "--pose" in sys.argv:
        # python3 guards_check.py --pose <arquivo.json>: grava como o servidor monta cada segurança (a foto 43_seguranca)
        path = sys.argv[sys.argv.index("--pose") + 1]
        state, results, error, logs = luau_exec.run(pose_script())
        if state != "COMPLETE" or not results:
            print("tarefa:", state, json.dumps(error, ensure_ascii=False) if error else "")
            return 1
        with open(path, "w", encoding="utf-8") as f:
            f.write(results[0])
        print("gravou", path)
        return 0
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return 0
    state, results, error, logs = luau_exec.run(script)
    if state != "COMPLETE" or not results:
        print("tarefa:", state, json.dumps(error, ensure_ascii=False) if error else "")
        if logs:
            print(json.dumps(logs, ensure_ascii=False)[:4000])
        return 1
    result = json.loads(results[0])
    lines, bad = check(result)
    print("\n".join(lines))
    print(f"\n{sum(1 for x in lines if x.startswith('ok'))} ok, {bad} falharam")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
