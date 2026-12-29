#!/usr/bin/env python3
"""
Confere o sistema Swaps (troca da versão em blocos pelo modelo 3D) num servidor do Roblox de verdade (Open Cloud, Luau Execution).

    python3 avenida/tools/smoke/swaps_check.py            # roda e confere (sai com 1 se algo falhar)
    python3 avenida/tools/smoke/swaps_check.py --script   # só imprime o script Luau que seria enviado

O script enviado troca ReplicatedStorage.Shared e ServerScriptService.Game pelos ModuleScripts do repositório (como o
game_check.py), cria modelos de teste em Models3D e âncoras de teste no Workspace, roda o Swaps.Init de verdade e confere:
  1. âncora A (escala 2, girada 90 graus): o clone entra em (10, 2, 20) com 4 x 4 x 4, sem colisão nem consulta; a peça
     em blocos sai do mapa (CullRules.Leftover); a Hitbox continua colidindo; Swapped = true. A que ainda serve fica, invisível
     e sem sombra: a que segura um letreiro (Sign), a dobradiça da porta (Hinge) e a que sente o toque (Bounce);
  2. chega atrasado: o modelo da âncora B entra em Models3D 0,5 s depois do Init e B troca em até 2 s;
  3. sem modelo: a âncora C fica igual (peça visível, sem Swapped);
  4. sem Pivot: o fundo da caixa fica no chão da âncora;
  5. cor por âncora: a âncora E (atributo Color_Body) repinta Body_FF0000 e deixa Trim_0000FF como está; a A (sem o atributo)
     fica com a cor do modelo;
  6. transparência por âncora (o vidro dos interiores): a âncora E (atributo Alpha_Trim = 0,6) deixa Trim_0000FF com
     Transparency 0,6 e o Body opaco; a A (sem o atributo) fica opaca;
  7. peças que se mexem (Task 13; a roda, as pás e os ponteiros, a lona do trampolim): na âncora F (escala 2, girada 90
     graus) os atributos Pivot_<Rótulo> (Vector3, o ponto no frame do modelo na escala 1) e Axis_<Rótulo> (o eixo) põem
     as peças <Rótulo>_... num Model filho do clone, chamado <Rótulo>, com o pivô no ponto (escalado e girado com a âncora)
     e o UpVector no eixo; o resto fica onde estava. Girar esse Model 180 graus no eixo (PivotTo(pivô * Angles(0, pi, 0)))
     leva a peça para o outro lado do eixo e descer o pivô (PivotTo(pivô * CFrame.new(0, -0,6, 0))) desce a peça: a tela
     mexe sem recalcular nada. A cor por âncora vale nelas também; rótulo sem peça não vira Model vazio; a âncora A (sem
     Pivot_) fica sem Model filho;
  8. escala por eixo (Task 19b; a cerca viva, o canteiro e a pedra): na âncora G (girada 90 graus) o Model3DScale em
     Vector3 (4, 1, 0,5) estica o modelo no frame dele: o corpo 2 x 2 x 2 com o centro em (1, 1, 1) vira 8 x 2 x 1 com o
     centro em (4, 1, 0,5) do frame da âncora;
  9. estrutura que continua colidindo (Task 17; a casca das lojas): na âncora H a peça Wall, que colide, fica quase
     invisível (Config.Combat.WallModelAlpha, abaixo do SeeThrough) e continua colidindo e na consulta: golpe e tiro não
     passam por ela (CombatRules.SeeThrough falso), como antes da troca; o enfeite em blocos (sem colisão) sai do mapa;
 10. a Hitbox (revisão final, I1): a da âncora A, invisível e colidindo, segura golpe e tiro (CombatRules.SeeThrough falso, com o
     Hitbox = true que o Combat manda);
 11. gráficos baixos (revisão final, I3): o ModelCull.luau DE VERDADE num ModuleScript, com o jogador local trocado por uma pasta
     falsa (atributo LowGfx) e a câmera por uma tabela com o CFrame. Com o LowGfx ligado e a câmera em A: o clone de K (a 700
     studs) sai do mapa (Parent nil) e o de A, F e H (perto) fica; a Hitbox de K continua no lugar e colidindo; a parede de H
     (a casca a WallModelAlpha) fica com LocalTransparencyModifier 1, colidindo e com a mesma Transparency; o modelo de L chega
     atrasado (LoadAsset lento) com L longe: o Swaps troca e o ModelCull tira o clone do mapa; a câmera pula para perto de K e
     L: na hora K e L voltam (o mesmo clone) e A e H saem, e F (com Pivot_, peça que se mexe) nunca sai; LowGfx desligado:
     tudo volta (o mesmo clone de antes em A) e a parede de H fica com LocalTransparencyModifier 0. E a loja de teste (Fachada, uma
     parede com letreiro e um item que gira, em Workspace.SmallShops, a 700 studs) some e volta inteira com a fachada dela: a parede e o
     item apagados só na tela, no mesmo lugar, o letreiro com o MaxDistance curto, o atributo Folded; na volta, tudo como estava; e o
    item cujo modelo chega com a loja já apagada (servidor novo) se apaga também;
 12. nenhum erro nem aviso no LogService.
A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja luau_exec.py). Nunca imprima cabeçalhos.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import game_check  # noqa: E402
import luau_exec  # noqa: E402


CULL = os.path.join(game_check.SRC, "StarterPlayer", "StarterPlayerScripts", "ModelCull.luau")
CULL_SWAP = [
    ("local player = Players.LocalPlayer", "local player = Players.LocalPlayer or _G.CullTestPlayer"),
    ("local camera = Workspace.CurrentCamera", "local camera = _G.CullTestCamera or Workspace.CurrentCamera"),
]


def cull_source():
    src = game_check.read(CULL)
    for old, new in CULL_SWAP:
        if src.count(old) != 1:
            raise SystemExit(f"ModelCull.luau: '{old}' não achado uma vez só (atualize o swaps_check.py)")
        src = src.replace(old, new)
    return src


def build_script():
    return "\n".join([
        "local SHARED_SOURCES = " + game_check.lua_list(game_check.modules(game_check.SHARED)),
        "local GAME_SOURCES = " + game_check.lua_list(game_check.modules(game_check.GAME)),
        "local CULL_SOURCE = " + game_check.long_string(cull_source()),
        """
local HttpService = game:GetService("HttpService")
local LogService = game:GetService("LogService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")
local out = { logs = {} }

local logConn = LogService.MessageOut:Connect(function(message, kind)
	if kind == Enum.MessageType.MessageError or kind == Enum.MessageType.MessageWarning then
		table.insert(out.logs, string.sub(message, 1, 300))
	end
end)

for _, old in { ReplicatedStorage:FindFirstChild("Shared"), ServerScriptService:FindFirstChild("Game"), ReplicatedStorage:FindFirstChild("Models3D"), Workspace:FindFirstChild("SwapsTest") } do
	old:Destroy()
end
local function makeFolder(parent, name, list)
	local folder = Instance.new("Folder")
	folder.Name = name
	for _, item in list do
		local m = Instance.new("ModuleScript")
		m.Name = item[1]
		m.Source = item[2]
		m.Parent = folder
	end
	folder.Parent = parent
	return folder
end
makeFolder(ReplicatedStorage, "Shared", SHARED_SOURCES)
local GameFolder = makeFolder(ServerScriptService, "Game", GAME_SOURCES)

local function newPart(parent, name, size, cf)
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Anchored = true
	p.Parent = parent
	return p
end

local models = Instance.new("Folder")
models.Name = "Models3D"
models.Parent = ReplicatedStorage

-- modelo com Pivot na origem e um corpo 2 x 2 x 2 com o centro em (0, 1, 0)
local function withPivot(name)
	local m = Instance.new("Model")
	m.Name = name
	newPart(m, "Body_FF0000", Vector3.new(2, 2, 2), CFrame.new(0, 1, 0)).Color = Color3.fromRGB(255, 0, 0) -- o Models pinta pelo nome
	local pivot = newPart(m, "Pivot", Vector3.new(0.2, 0.2, 0.2), CFrame.new(0, 0, 0))
	pivot.Transparency = 1
	local script = Instance.new("Script")
	script.Name = "Vindo"
	script.Parent = m
	return m
end
withPivot("TesteSwap").Parent = models
local colored = withPivot("TesteCor")
newPart(colored, "Trim_0000FF", Vector3.new(1, 1, 1), CFrame.new(0, 3, 0)).Color = Color3.fromRGB(0, 0, 255)
colored.Parent = models
-- peças que se mexem: duas cores da Roda (uma peça cada), a Lona que sobe e desce e o corpo que fica parado
local moving = withPivot("TesteGiro")
newPart(moving, "Roda_00FF00", Vector3.new(1, 1, 1), CFrame.new(2, 3, 0))
newPart(moving, "Roda_0000FF_Neon", Vector3.new(1, 1, 1), CFrame.new(-2, 3, 0))
newPart(moving, "Lona_FFFF00", Vector3.new(2, 0.2, 2), CFrame.new(0, 0.5, 2))
moving.Parent = models
-- escala por eixo: o corpo fora do eixo (centro em (1, 1, 1)), para conferir que o centro estica junto
local stretch = Instance.new("Model")
stretch.Name = "TesteEstica"
newPart(stretch, "Body_FF0000", Vector3.new(2, 2, 2), CFrame.new(1, 1, 1))
newPart(stretch, "Pivot", Vector3.new(0.2, 0.2, 0.2), CFrame.new(0, 0, 0)).Transparency = 1
stretch.Parent = models
local noPivot = Instance.new("Model")
noPivot.Name = "SemPivot"
newPart(noPivot, "Body_00FF00", Vector3.new(2, 2, 2), CFrame.new(0, 3, 0))
noPivot.Parent = models

local root = Instance.new("Folder")
root.Name = "SwapsTest"
root.Parent = Workspace
local function newAnchor(name, model3d, scale, cf)
	local m = Instance.new("Model")
	m.Name = name
	m:SetAttribute("Model3D", model3d)
	if scale then
		m:SetAttribute("Model3DScale", scale)
	end
	local a = newPart(m, "Anchor", Vector3.new(0.2, 0.2, 0.2), cf)
	a.Transparency = 1
	a.CanCollide = false
	local block = newPart(m, "Block", Vector3.new(3, 3, 3), cf * CFrame.new(0, 1.5, 0))
	block.CanCollide, block.CanTouch, block.CanQuery = false, false, false -- o enfeite em blocos do mapa não colide
	newPart(m, "Hitbox", Vector3.new(3, 3, 3), cf * CFrame.new(0, 1.5, 0)).Transparency = 1
	m.Parent = root
	return m
end
local A = newAnchor("A", "TesteSwap", 2, CFrame.new(10, 0, 20) * CFrame.Angles(0, math.rad(90), 0))
-- as peças em blocos que ainda servem depois da troca
local keptNames = { "Sign", "Hinge", "Bounce" }
for i, name in keptNames do
	local p = newPart(A, name, Vector3.new(1, 1, 1), CFrame.new(10, 3 + i, 20))
	p.CanCollide, p.CanTouch, p.CanQuery = false, name == "Bounce", false
	if name == "Sign" then
		Instance.new("SurfaceGui").Parent = p
	end
end
local B = newAnchor("B", "TesteTarde", nil, CFrame.new(30, 0, 20))
local C = newAnchor("C", "NaoExiste", nil, CFrame.new(50, 0, 20))
local D = newAnchor("D", "SemPivot", nil, CFrame.new(70, 0, 20))
local E = newAnchor("E", "TesteCor", nil, CFrame.new(90, 0, 20))
E:SetAttribute("Color_Body", Color3.fromRGB(10, 200, 30))
E:SetAttribute("Color_Outro", Color3.fromRGB(1, 2, 3)) -- rótulo que o modelo não tem: nada acontece
E:SetAttribute("Alpha_Trim", 0.6)
E:SetAttribute("Alpha_Outro", 0.3) -- rótulo que o modelo não tem: nada acontece
local F = newAnchor("F", "TesteGiro", 2, CFrame.new(110, 0, 20) * CFrame.Angles(0, math.rad(90), 0))
F:SetAttribute("Pivot_Roda", Vector3.new(0, 3, 0))
F:SetAttribute("Axis_Roda", Vector3.new(0, 0, 1))
F:SetAttribute("Pivot_Lona", Vector3.new(0, 0.5, 2))
F:SetAttribute("Axis_Lona", Vector3.new(0, 1, 0))
F:SetAttribute("Pivot_Nada", Vector3.new(0, 1, 0)) -- rótulo que o modelo não tem: nenhum Model vazio
F:SetAttribute("Axis_Nada", Vector3.new(0, 1, 0))
F:SetAttribute("Color_Roda", Color3.fromRGB(9, 9, 9))
F:SetAttribute("Spin", "Roda:0.5")
local G = newAnchor("G", "TesteEstica", Vector3.new(4, 1, 0.5), CFrame.new(130, 0, 20) * CFrame.Angles(0, math.rad(90), 0))
-- H: a casca de uma loja (Task 17): a parede em blocos colide (a estrutura continua colidindo depois da troca)
local H = newAnchor("H", "TesteSwap", nil, CFrame.new(150, 0, 20))
newPart(H, "Wall", Vector3.new(6, 4, 1), CFrame.new(150, 2, 23))
-- e o letreiro que só vale na versão em blocos (as lojinhas), na parede que continua
local onlyBlock = Instance.new("SurfaceGui")
onlyBlock:SetAttribute("BlockOnly", true)
onlyBlock.Parent = H.Wall
-- gráficos baixos (item 11): K longe, com o modelo pronto; L longe, com o modelo atrasado
local K = newAnchor("K", "TesteSwap", nil, CFrame.new(710, 0, 20))
local Lt = newAnchor("L", "TesteCullTarde", nil, CFrame.new(710, 0, 60))
-- a loja de teste, longe: a fachada, a parede com um letreiro e o item que gira
local shop = Instance.new("Model")
shop.Name = "TesteLoja"
newAnchor("Fachada", "TesteSwap", nil, CFrame.new(710, 0, 90)).Parent = shop
newPart(shop, "Parede", Vector3.new(6, 4, 1), CFrame.new(710, 2, 95))
Instance.new("SurfaceGui").Parent = shop.Parede
local gem = newAnchor("Item", "TesteGiro", nil, CFrame.new(706, 0, 94))
gem:SetAttribute("Pivot_Roda", Vector3.new(0, 3, 0))
gem:SetAttribute("Axis_Roda", Vector3.new(0, 0, 1))
gem.Parent = shop
-- e um que gira, mas cujo modelo chega atrasado, com a loja já apagada de longe
local slow = newAnchor("ItemTarde", "TesteCullTarde", nil, CFrame.new(702, 0, 94))
slow:SetAttribute("Pivot_Roda", Vector3.new(0, 3, 0))
slow:SetAttribute("Axis_Roda", Vector3.new(0, 0, 1))
slow.Parent = shop
shop.Parent = Workspace:WaitForChild("SmallShops")

local Swaps = require(GameFolder.Swaps)
local t0 = os.clock()
local okInit, errInit = pcall(Swaps.Init)
out.init = { ok = okInit, err = if okInit then false else tostring(errInit), seconds = os.clock() - t0 }

local function v3(v) return { v.X, v.Y, v.Z } end

-- A
local a3d = A:FindFirstChild("Model3D")
out.a = { swapped = A:GetAttribute("Swapped") == true, has3D = a3d ~= nil }
if a3d then
	local body = a3d:FindFirstChild("Body_FF0000")
	out.a.body = body ~= nil
	if body then
		out.a.pos = v3(body.Position)
		out.a.size = v3(body.Size)
		out.a.collide, out.a.query, out.a.touch, out.a.anchored = body.CanCollide, body.CanQuery, body.CanTouch, body.Anchored
	end
	out.a.pivotGone = a3d:FindFirstChild("Pivot") == nil
	local scripts = 0
	for _, d in a3d:GetDescendants() do
		if d:IsA("LuaSourceContainer") then scripts += 1 end
	end
	out.a.scripts = scripts
end
out.a.blockGone = A:FindFirstChild("Block") == nil
out.a.kept = {}
for _, name in keptNames do
	local p = A:FindFirstChild(name)
	out.a.kept[name] = p ~= nil and p.Transparency == 1 and p.CastShadow == false
end
out.a.hitboxCollide = A.Hitbox.CanCollide
out.a.hitboxTransparency = A.Hitbox.Transparency
out.a.anchorTransparency = A.Anchor.Transparency

-- B chega atrasado
out.b = { before = B:GetAttribute("Swapped") == true }
task.delay(0.5, function()
	withPivot("TesteTarde").Parent = models
end)
local waited = 0
while waited < 2 and B:GetAttribute("Swapped") ~= true do
	task.wait(0.1)
	waited += 0.1
end
out.b.after = B:GetAttribute("Swapped") == true
out.b.has3D = B:FindFirstChild("Model3D") ~= nil
out.b.blockGone = B:FindFirstChild("Block") == nil
out.b.seconds = waited

-- C sem modelo
out.c = { swapped = C:GetAttribute("Swapped"), has3D = C:FindFirstChild("Model3D") ~= nil, blockTransparency = C.Block.Transparency }

-- D sem Pivot
local d3d = D:FindFirstChild("Model3D")
out.d = { has3D = d3d ~= nil }
if d3d then
	local body = d3d:FindFirstChild("Body_00FF00")
	out.d.pos = v3(body.Position)
	out.d.bottom = body.Position.Y - body.Size.Y / 2
end

-- E: cor por âncora
local e3d = E:FindFirstChild("Model3D")
out.e = { has3D = e3d ~= nil }
local function rgb(c) return { math.round(c.R * 255), math.round(c.G * 255), math.round(c.B * 255) } end
if e3d then
	out.e.body = rgb(e3d:FindFirstChild("Body_FF0000").Color)
	out.e.trim = rgb(e3d:FindFirstChild("Trim_0000FF").Color)
	out.e.trimAlpha = e3d:FindFirstChild("Trim_0000FF").Transparency
	out.e.bodyAlpha = e3d:FindFirstChild("Body_FF0000").Transparency
end
out.a.bodyAlpha = a3d and a3d:FindFirstChild("Body_FF0000").Transparency or false
out.a.bodyColor = a3d and rgb(a3d:FindFirstChild("Body_FF0000").Color) or false

-- F: peças que se mexem
local f3d = F:FindFirstChild("Model3D")
out.f = { has3D = f3d ~= nil }
if f3d then
	local roda, lona = f3d:FindFirstChild("Roda"), f3d:FindFirstChild("Lona")
	out.f.rodaModel = roda ~= nil and roda:IsA("Model")
	out.f.lonaModel = lona ~= nil and lona:IsA("Model")
	out.f.nada = f3d:FindFirstChild("Nada") ~= nil
	out.f.bodyDirect = f3d:FindFirstChild("Body_FF0000") ~= nil and f3d.Body_FF0000.Parent == f3d
	if out.f.rodaModel then
		local kids = {}
		for _, k in roda:GetChildren() do
			table.insert(kids, k.Name)
		end
		table.sort(kids)
		out.f.rodaKids = kids
		local green = roda:FindFirstChild("Roda_00FF00")
		local pivot = roda:GetPivot()
		out.f.rodaPivot = v3(pivot.Position)
		out.f.rodaUp = v3(pivot.UpVector)
		out.f.rodaColor = green and rgb(green.Color) or false
		out.f.rodaCollide = green and green.CanCollide or false
		out.f.before = green and v3(green.Position) or false
		roda:PivotTo(pivot * CFrame.Angles(0, math.pi, 0))
		out.f.after = green and v3(green.Position) or false
	end
	if out.f.lonaModel then
		local pivot = lona:GetPivot()
		out.f.lonaPivot = v3(pivot.Position)
		out.f.lonaUp = v3(pivot.UpVector)
		lona:PivotTo(pivot * CFrame.new(0, -0.6, 0))
		out.f.lonaAfter = v3(lona.Lona_FFFF00.Position)
	end
end
-- G: escala por eixo
local g3d = G:FindFirstChild("Model3D")
out.g = { has3D = g3d ~= nil }
if g3d and g3d:FindFirstChild("Body_FF0000") then
	local body = g3d.Body_FF0000
	out.g.pos = v3(body.Position)
	out.g.size = v3(body.Size)
	out.g.right = v3(body.CFrame.RightVector)
end

-- H: a estrutura que colide
local wallH = H:FindFirstChild("Wall")
local CombatRules = require(ReplicatedStorage.Shared.CombatRules)
local Config = require(ReplicatedStorage.Shared.Config)
out.h = { swapped = H:GetAttribute("Swapped") == true, alphaWanted = Config.Combat.WallModelAlpha }
if wallH then
	out.h.wallTransparency = wallH.Transparency
	out.h.wallCollide, out.h.wallQuery, out.h.wallShadow = wallH.CanCollide, wallH.CanQuery, wallH.CastShadow
	out.h.seeThrough = CombatRules.SeeThrough({
		IsPart = true,
		Gate = false,
		Transparency = wallH.Transparency,
		CanCollide = wallH.CanCollide,
		Character = false,
		Hitbox = false,
	})
end
out.h.blockGone = H:FindFirstChild("Block") == nil
out.h.textGone = wallH ~= nil and wallH:FindFirstChildWhichIsA("SurfaceGui") == nil
-- a Hitbox de A (revisão final, I1): invisível e colidindo, segura golpe e tiro
out.a.hitboxSeeThrough = CombatRules.SeeThrough({
	IsPart = true,
	Gate = false,
	Transparency = A.Hitbox.Transparency,
	CanCollide = A.Hitbox.CanCollide,
	Character = false,
	Hitbox = A.Hitbox.Name == "Hitbox",
})

-- 11) gráficos baixos: o ModelCull de verdade com um jogador e uma câmera falsos
do
	local r = {}
	out.cull = r
	local fakePlayer = Instance.new("Folder")
	fakePlayer.Name = "CullTestPlayer"
	_G.CullTestPlayer = fakePlayer
	_G.CullTestCamera = { CFrame = CFrame.new(10, 5, 20) }
	local holder = makeFolder(ReplicatedStorage, "CullCheck", { { "ModelCull", CULL_SOURCE } })
	local function has(anchor)
		return anchor:FindFirstChild("Model3D")
	end
	local before = { A = has(A), F = has(F), H = has(H), K = has(K) }
	local letters = shop.Parede:FindFirstChildOfClass("SurfaceGui")
	local far = letters.MaxDistance
	local function shopNow()
		local jewel = has(gem)
		local piece = jewel and jewel:FindFirstChildWhichIsA("BasePart", true)
		return {
			front = has(shop.Fachada) ~= nil, wall = shop.Parede.LocalTransparencyModifier, item = piece and piece.LocalTransparencyModifier or -1,
			gui = letters.MaxDistance, folded = shop:GetAttribute("Folded") == true, collide = shop.Parede.CanCollide and shop.Parede.Transparency == 0,
		}
	end
	-- quanto as peças do modelo atrasado da loja aparecem (nil: ainda não chegou): o menos e o mais apagado
	local function slowNow()
		local late = has(slow)
		if not late then
			return nil
		end
		local least, most = 1, 0
		for _, d in late:GetDescendants() do
			if d:IsA("BasePart") then
				least, most = math.min(least, d.LocalTransparencyModifier), math.max(most, d.LocalTransparencyModifier)
			end
		end
		return { least, most }
	end
	r.guiFar, r.shopBefore, r.slowBefore = far, shopNow(), slowNow() == nil
	r.ready = before.A ~= nil and before.F ~= nil and before.H ~= nil and before.K ~= nil
	local details = require(ReplicatedStorage.Shared.Config).Details
	local tiny = details.Size
	details.Size = 0 -- primeiro, a regra de sempre: nada é miúdo (todos os modelos de teste são pequenos)
	local okStart, errStart = pcall(function()
		fakePlayer:SetAttribute("LowGfx", true)
		require(holder.ModelCull).Start()
	end)
	r.startErr = if okStart then false else tostring(errStart)
	task.wait(2)
	r.near = { A = has(A) ~= nil, F = has(F) ~= nil, H = has(H) ~= nil }
	r.farHidden = has(K) == nil and before.K ~= nil and before.K.Parent == nil
	r.farHitbox = K:FindFirstChild("Hitbox") ~= nil and K.Hitbox.CanCollide and K.Hitbox.Parent == K
	r.farSwapped = K:GetAttribute("Swapped") == true
	r.shopFar = shopNow()
	local wall = H:FindFirstChild("Wall")
	r.shellLtm = wall and wall.LocalTransparencyModifier or -1
	r.shellCollide = wall ~= nil and wall.CanCollide
	r.shellTransparency = wall and wall.Transparency or -1
	-- o modelo atrasado de L chega com L longe
	r.lateBefore = Lt:GetAttribute("Swapped") == true
	withPivot("TesteCullTarde").Parent = models
	task.wait(2)
	r.lateSwapped = Lt:GetAttribute("Swapped") == true
	r.lateHidden = has(Lt) == nil
	r.slowFar = slowNow()
	-- a câmera pula para perto de K e L: na hora (a volta toda num quadro)
	_G.CullTestCamera = { CFrame = CFrame.new(710, 5, 40) }
	task.wait(0.3)
	r.shopBack, r.slowBack = shopNow(), slowNow()
	r.jump = { K = has(K) == before.K, L = has(Lt) ~= nil, A = has(A) == nil, H = has(H) == nil, F = has(F) == before.F }
	-- desligado: tudo volta
	fakePlayer:SetAttribute("LowGfx", false)
	task.wait(0.3)
	r.off = { A = has(A) == before.A, H = has(H) == before.H, K = has(K) == before.K, L = has(Lt) ~= nil, F = has(F) == before.F }
	r.shellLtmOff = wall and wall.LocalTransparencyModifier or -1
	-- o miúdo some de longe com gráficos normais, e volta quando a câmera chega
	details.Size = tiny
	task.wait(1)
	r.tinyFar = { A = has(A) == nil, H = has(H) == nil, K = has(K) == before.K, F = has(F) == before.F }
	_G.CullTestCamera = { CFrame = CFrame.new(10, 5, 20) }
	task.wait(0.3)
	r.tinyBack = { A = has(A) == before.A, H = has(H) == before.H, K = has(K) == nil, F = has(F) == before.F }
	_G.CullTestPlayer = nil
	_G.CullTestCamera = nil
	holder:Destroy()
end

local aModels = 0
for _, k in (a3d and a3d:GetChildren() or {}) do
	if k:IsA("Model") then aModels += 1 end
end
out.a.childModels = aModels

task.wait(0.5)
logConn:Disconnect()
root:Destroy()
shop:Destroy()
models:Destroy()
return HttpService:JSONEncode(out)
""",
    ])


def check(out):
    failures = 0

    def row(ok, text):
        nonlocal failures
        if not ok:
            failures += 1
        print(("OK   " if ok else "FALHA ") + text)

    def near(a, b, tol=0.01):
        return all(abs(x - y) <= tol for x, y in zip(a, b))

    fmt = lambda v: "(" + ", ".join(f"{x:.2f}" for x in v) + ")"  # noqa: E731
    row(out["init"]["ok"], "Swaps.Init sem erro" + ("" if out["init"]["ok"] else f": {out['init']['err']}"))
    row(out["init"]["seconds"] < 0.5, f"Swaps.Init não bloqueia ({out['init']['seconds']:.3f} s)")

    a = out["a"]
    row(a["swapped"] and a["has3D"], "A: trocada (Swapped, filho Model3D)")
    if a.get("body"):
        row(near(a["pos"], (10, 2, 20)), f"A: corpo em {fmt(a['pos'])} (esperado (10.00, 2.00, 20.00))")
        row(near(a["size"], (4, 4, 4)), f"A: corpo com {fmt(a['size'])} (escala 2: 4 x 4 x 4)")
        row(not a["collide"] and not a["query"] and not a["touch"] and a["anchored"], "A: corpo ancorado, sem colisão, toque nem consulta")
    else:
        row(False, "A: sem o corpo Body_FF0000 no clone")
    row(a.get("pivotGone", False), "A: a peça Pivot foi apagada")
    row(a.get("scripts", 1) == 0, "A: sem scripts no clone")
    row(a["blockGone"] is True, "A: a peça em blocos que sobrou saiu do mapa")
    row(all(a["kept"].get(k) is True for k in ("Sign", "Hinge", "Bounce")),
        f"A: a que segura um letreiro, a dobradiça e a que sente o toque ficam, invisíveis e sem sombra ({a['kept']})")
    row(a["hitboxCollide"] and a["hitboxTransparency"] == 1, "A: Hitbox continua colidindo e invisível")
    row(a["anchorTransparency"] == 1, "A: Anchor continua fantasma")

    b = out["b"]
    row(not b["before"], "B: ainda em blocos logo depois do Init (modelo ainda não chegou)")
    row(b["after"] and b["has3D"] and b["blockGone"] is True, f"B: chega atrasado e troca ({b['seconds']:.1f} s depois do Init)")

    c = out["c"]
    row(c.get("swapped") is None and not c["has3D"] and c["blockTransparency"] == 0, "C: sem modelo, fica igual (Block visível, sem Swapped)")

    d = out["d"]
    row(d["has3D"] and abs(d.get("bottom", 99)) < 0.01, f"D: sem Pivot, o fundo da caixa no chão (fundo y = {d.get('bottom', float('nan')):.2f})")

    e = out["e"]
    row(e["has3D"] and e.get("body") == [10, 200, 30], f"E: Color_Body pinta Body_FF0000 de verde ({e.get('body')})")
    row(e["has3D"] and e.get("trim") == [0, 0, 255], f"E: Trim_0000FF fica como está ({e.get('trim')})")
    row(a.get("bodyColor") == [255, 0, 0], f"A: sem Color_ a cor do modelo continua ({a.get('bodyColor')})")
    row(e["has3D"] and abs(e.get("trimAlpha", -1) - 0.6) < 1e-3, f"E: Alpha_Trim deixa Trim_0000FF transparente ({e.get('trimAlpha')})")
    row(e["has3D"] and e.get("bodyAlpha") == 0, f"E: o Body (sem Alpha_) fica opaco ({e.get('bodyAlpha')})")
    row(a.get("bodyAlpha") == 0, f"A: sem Alpha_ o modelo fica opaco ({a.get('bodyAlpha')})")

    f = out["f"]
    row(f["has3D"] and f.get("rodaModel") and f.get("lonaModel"), "F: a Roda e a Lona viram Models filhos do clone")
    row(f.get("rodaKids") == ["Roda_0000FF_Neon", "Roda_00FF00"], f"F: as duas peças Roda_... dentro do Model Roda ({f.get('rodaKids')})")
    row(bool(f.get("bodyDirect")), "F: o corpo (sem Pivot_) fica direto no clone")
    row(f["has3D"] and not f.get("nada"), "F: rótulo sem peça não vira Model")
    row(near(f.get("rodaPivot", (9e9,) * 3), (110, 6, 20)), f"F: pivô da Roda no centro de giro {fmt(f.get('rodaPivot', (0, 0, 0)))} (esperado (110.00, 6.00, 20.00))")
    row(near(f.get("rodaUp", (0, 0, 0)), (1, 0, 0), 1e-3), f"F: UpVector da Roda no eixo girado {fmt(f.get('rodaUp', (0, 0, 0)))} (esperado (1, 0, 0))")
    row(near(f.get("before") or (9e9,) * 3, (110, 6, 16)) and near(f.get("after") or (9e9,) * 3, (110, 6, 24)),
        f"F: girar o Model 180 graus no eixo leva a peça de {fmt(f.get('before') or (0, 0, 0))} para {fmt(f.get('after') or (0, 0, 0))} (esperado (110, 6, 24))")
    row(f.get("rodaColor") == [9, 9, 9] and f.get("rodaCollide") is False, f"F: Color_Roda pinta a peça que se mexe, sem colisão ({f.get('rodaColor')})")
    row(near(f.get("lonaPivot", (9e9,) * 3), (114, 1, 20)) and near(f.get("lonaUp", (0, 0, 0)), (0, 1, 0), 1e-3),
        f"F: pivô da Lona {fmt(f.get('lonaPivot', (0, 0, 0)))} com o UpVector para cima")
    row(near(f.get("lonaAfter", (9e9,) * 3), (114, 0.4, 20)), f"F: descer o pivô da Lona 0,6 desce a peça ({fmt(f.get('lonaAfter', (0, 0, 0)))})")
    row(a.get("childModels") == 0, f"A: sem Pivot_ nenhum Model filho ({a.get('childModels')})")

    g = out["g"]
    row(g["has3D"] and near(g.get("size", (0, 0, 0)), (8, 2, 1)), f"G: Model3DScale (4, 1, 0,5) estica o corpo para {fmt(g.get('size', (0, 0, 0)))} (8 x 2 x 1)")
    row(near(g.get("pos", (9e9,) * 3), (130.5, 1, 16)) and near(g.get("right", (0, 0, 0)), (0, 0, -1), 1e-3),
        f"G: o centro estica junto, no frame da âncora girada: {fmt(g.get('pos', (0, 0, 0)))} (esperado (130.50, 1.00, 16.00))")

    h = out["h"]
    row(h["swapped"] and abs(h.get("wallTransparency", -1) - h["alphaWanted"]) < 1e-6 and h.get("wallShadow") is False,
        f"H: a estrutura que colide fica quase invisível ({h.get('wallTransparency')}, WallModelAlpha {h['alphaWanted']}), sem sombra")
    row(h.get("wallCollide") is True and h.get("wallQuery") is True and h.get("seeThrough") is False,
        "H: a estrutura continua colidindo e na consulta, e golpe e tiro não passam (CombatRules.SeeThrough falso)")
    row(h["blockGone"] is True, "H: o enfeite em blocos (sem colisão) saiu do mapa")
    row(h.get("textGone") is True, "H: o letreiro que só vale na versão em blocos (BlockOnly) saiu, e a parede ficou")

    row(a.get("hitboxSeeThrough") is False, "A: a Hitbox invisível que colide segura golpe e tiro (CombatRules.SeeThrough falso, I1)")

    cull = out.get("cull") or {}
    alpha = h["alphaWanted"]
    row(cull.get("ready") and not cull.get("startErr"), "gráficos baixos: ModelCull.Start sem erro, com A, F, H e K trocadas"
        + (f": {cull.get('startErr')}" if cull.get("startErr") else ""))
    near_ok = cull.get("near") or {}
    row(cull.get("farHidden") is True and all(near_ok.get(k) for k in "AFH"),
        f"gráficos baixos: o clone de K (a 700 studs) sai do mapa e os de perto ficam ({near_ok})")
    row(cull.get("farHitbox") is True and cull.get("farSwapped") is True, "gráficos baixos: a Hitbox de K fica no lugar e colidindo")
    row(cull.get("shellLtm") == 1 and cull.get("shellCollide") is True and abs(cull.get("shellTransparency", -1) - alpha) < 1e-6,
        f"gráficos baixos: a casca de H some só da tela (LocalTransparencyModifier {cull.get('shellLtm')}), colidindo e com a "
        f"mesma Transparency ({cull.get('shellTransparency')})")
    row(cull.get("lateBefore") is False and cull.get("lateSwapped") is True and cull.get("lateHidden") is True,
        "gráficos baixos: o modelo de L chega atrasado com L longe: o Swaps troca e o ModelCull tira o clone do mapa")
    jump = cull.get("jump") or {}
    row(all(jump.get(k) for k in ("K", "L", "A", "H", "F")),
        f"gráficos baixos: a câmera pula para K e L: K e L voltam (o mesmo clone), A e H saem, F (peça que se mexe) fica ({jump})")
    was, away, home = (cull.get(k) or {} for k in ("shopBefore", "shopFar", "shopBack"))
    row(was.get("front") and was.get("wall") == 0 and was.get("item") == 0 and away.get("front") is False and away.get("wall") == 1 and away.get("item") == 1
        and 0 < away.get("gui", 0) < 1 and away.get("folded") is True and away.get("collide") is True,
        f"gráficos baixos: longe, a fachada leva a loja inteira, só na tela, e a parede continua colidindo ({away})")
    row(home == was and home.get("gui") == cull.get("guiFar"), f"gráficos baixos: perto de novo, a loja volta exatamente como era ({home})")
    row(cull.get("slowBefore") is True and cull.get("slowFar") == [1, 1] and cull.get("slowBack") == [0, 0],
        f"gráficos baixos: o modelo que chega com a loja já apagada não fica solto no ar, e de perto aparece (longe {cull.get('slowFar')}, perto {cull.get('slowBack')})")
    off = cull.get("off") or {}
    row(all(off.get(k) for k in ("A", "H", "K", "L", "F")) and cull.get("shellLtmOff") == 0,
        f"gráficos baixos desligado: tudo volta, com o mesmo clone, e a casca de H aparece de novo ({off}, "
        f"LocalTransparencyModifier {cull.get('shellLtmOff')})")

    far, back = cull.get("tinyFar") or {}, cull.get("tinyBack") or {}
    row(all(far.get(k) for k in "AHKF") and all(back.get(k) for k in "AHKF"),
        f"gráficos normais: o miúdo some de longe ({far}) e volta, o mesmo clone, quando a câmera chega ({back})")

    row(not out["logs"], "nenhum erro nem aviso no LogService" + ("" if not out["logs"] else ": " + " | ".join(out["logs"][:3])))
    return failures


def main():
    script = build_script()
    if "--script" in sys.argv:
        print(script)
        return
    state, results, error, _logs = luau_exec.run(script, timeout="120s", wait=180)
    if state != "COMPLETE":
        print(f"FALHA tarefa {state}: {error}")
        sys.exit(1)
    failures = check(json.loads(results[0]))
    print(f"\n{failures} falha(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
