--[[
	Bases em 3D por completo (Task 27): o PlotBuilder de verdade no Lune (pelo shim da prévia), nos terrenos do lugar gerado,
	sem e com modelos 3D falsos em Models3D (Cerca1..3, Farm, Esteira1, Maquina1..15), confere:
	- em cima da base não há peça nenhuma: o nome do dono é da tela (WorldSigns) e encolhe de longe;
	- sem modelo (versão em blocos, nada some): a esteira (Treadmill: a lona Belt e o painel Console colidem, a placa da parte D
	  no Attachment SignPoint do painel) em todo terreno, na âncora Treadmill, com o giro e a altura do palco dela, do lado de fora do
	  muro, com o painel (-X) para a praça e tudo em cima do palco (sem a âncora: At, Yaw e Up do Config);
	- com a Farm do Blender: o FarmMachine<k> fica como uma âncora do mapa (a peça fantasma Anchor no frame da máquina, o
	  clone Model3D sem a Pivot, os atributos Pivot_/Axis_ de cada peça que se mexe, Spin e Print do Config) e o Rolo e a
	  Nota viram Models filhos do clone com o pivô no ponto e o UpVector no eixo; a base e o corpo em blocos ficam colidindo,
	  quase invisíveis (segura golpe e tiro, como a casa), e os enfeites em blocos saem;
	- com a Cerca<n>: o portão desenhado nela (Portao_..., uma malha só) sai, a tela do alambrado (Tela_...) fica translúcida como a tela
	  em blocos e o muro ganha a luz dos lampiões do portão;
	- com o Portao<n>: ele entra na peça Gate, no frame do portão (no chão, no meio do vão), sem colisão e com a tela translúcida; o Gate
	  fica invisível e sólido. Sem ele (terreno 5), as folhas em blocos, cada peça dizendo de que folha é (Leaf);
	- com a Esteira: o modelo no frame certo (pela peça Pivot), sem colisão; a lona e o painel em blocos colidindo, quase
	  invisíveis; o SignPoint continua no painel.
	- a tela da esteira (parte D, Task 6), com e sem o modelo: a placa ScreenBoard no SignPoint, em cima do painel (invisível,
	  sem colisão, do tamanho do Config.PlotLook.Treadmill.Screen, virada para a lona), e o SurfaceGui TreadmillScreen na
	  Console com Adornee nela, o título, a velocidade e a barra vazios (a tela de cada jogador escreve).
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local PLACE = "avenida/place/AvenidaDoAssalto.rbxlx"
local SHARED = "avenida/src/ReplicatedStorage/Shared"
local BUILDER = "avenida/src/ServerScriptService/Game/PlotBuilder.luau"
local EPS = 1e-3

local CF = roblox.CFrame
local V3 = roblox.Vector3

local function near(a: any, b: any, eps: number?): boolean
	return (a - b).Magnitude < (eps or EPS)
end

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local CombatRules = t.require("ReplicatedStorage/Shared/CombatRules")
	local Look = Config.PlotLook
	local hidden = Config.Combat.WallModelAlpha
	local function seeThrough(part: any): boolean
		return CombatRules.SeeThrough({
			IsPart = true,
			Gate = part:GetAttribute("GatePlot") ~= nil,
			Transparency = part.Transparency,
			CanCollide = part.CanCollide,
			Character = false,
			Hitbox = part.Name == "Hitbox",
		})
	end
	local Shim = luau.load(fs.readFile("avenida/tools/preview/plotshim.luau"), { debugName = "plotshim" })()
	local sources = { PlotBuilder = fs.readFile(BUILDER) }
	for _, entry in fs.readDir(SHARED) do
		if string.sub(entry, -5) == ".luau" then
			sources[string.sub(entry, 1, -6)] = fs.readFile(SHARED .. "/" .. entry)
		end
	end
	t.check(fs.isFile(PLACE), "falta o lugar gerado (python3 avenida/builder/build.py)")
	local game = roblox.deserializePlace(fs.readFile(PLACE))
	local plots = game:GetService("Workspace"):FindFirstChild("Plots")
	local function plotModel(i: number): any
		for _, p in plots:GetChildren() do
			if p:GetAttribute("Index") == i then
				return p
			end
		end
		return nil
	end
	local function color(rgb: { number }): any
		return roblox.Color3.fromRGB(rgb[1], rgb[2], rgb[3])
	end
	local function sameColor(a: any, b: any): boolean
		return math.abs(a.R - b.R) < 0.003 and math.abs(a.G - b.G) < 0.003 and math.abs(a.B - b.B) < 0.003
	end
	local function local3(plot: any, name: string): any
		return plot:FindFirstChild("Anchors"):FindFirstChild(name).CFrame.Position
	end
	local T, M = Look.Treadmill, Look.Machine
	local SPOT = CF.new(T.At[1], T.Up, T.At[2]) * CF.Angles(0, math.rad(T.Yaw), 0) -- o lugar da esteira, no frame do terreno

	-- a tela da esteira (parte D, Task 6): a placa ScreenBoard no SignPoint (em cima do painel, invisível, sem colisão, toque
	-- nem consulta, W × H virada para a lona) e o SurfaceGui TreadmillScreen na Console com Adornee na placa, na face +X, com o
	-- título, a velocidade e a barra vazios (a tela de cada jogador escreve) e a barra sem nada cheio
	local function checkScreen(tread: any, frame: any, label: string)
		local console = tread:FindFirstChild("Console")
		local board = tread:FindFirstChild("ScreenBoard")
		local gui = console and console:FindFirstChild("TreadmillScreen")
		local SC = T.Screen
		t.check(board ~= nil and board:IsA("BasePart"), label .. ": placa ScreenBoard da tela")
		t.check(gui ~= nil and gui:IsA("SurfaceGui"), label .. ": tela TreadmillScreen na Console")
		if not (board and gui) then
			return
		end
		t.check(board.Transparency >= 1 and not board.CanCollide and not board.CanQuery and not board.CanTouch,
			label .. ": a placa da tela invisível, sem colisão, toque nem consulta")
		local rel = frame:ToObjectSpace(board.CFrame)
		t.check(near(rel.Position, V3.new(T.SignPoint[1], T.SignPoint[2], 0)), label .. ": a placa no SignPoint " .. tostring(rel.Position))
		t.check(near(rel.RightVector, V3.new(1, 0, 0)) and near(board.Size, V3.new(SC.Thick, SC.H, SC.W)),
			label .. ": a placa W × H virada para a lona (+X)")
		t.check(rel.Position.Y - SC.H / 2 > T.Console.Top, label .. ": a placa em cima do painel (não entra nele)")
		t.check(gui.Adornee == board and gui.Face == roblox.Enum.NormalId.Right and gui.LightInfluence == 0,
			label .. ": a tela na face +X da placa, sem sombra")
		local panel = gui:FindFirstChild("Panel")
		t.check(panel ~= nil, label .. ": quadro da tela")
		if panel then
			local title, bar = panel:FindFirstChild("Title"), panel:FindFirstChild("Bar")
			local fill, speed = bar and bar:FindFirstChild("Fill"), bar and bar:FindFirstChild("Speed")
			t.check(title and title:IsA("TextLabel") and title.Text == "" and title.TextScaled, label .. ": título vazio (a tela escreve)")
			t.check(speed and speed:IsA("TextLabel") and speed.Text == "", label .. ": velocidade vazia (a tela escreve)")
			t.check(fill and fill:IsA("Frame") and fill.Size.X.Scale == 0, label .. ": a barra começa vazia")
		end
	end

	---------------------------------------------------------------- sem modelos: a versão em blocos
	local plain = Shim.Load(sources)
	for index = 1, Config.Map.PlotCount do
		local plot = plotModel(index)
		t.check(plot ~= nil, "terreno " .. index)
		if not plot then
			continue
		end
		local label = "terreno " .. index .. " em blocos"
		t.check(plot:FindFirstChild("Anchors"):FindFirstChild("Treadmill") ~= nil, label .. ": âncora Treadmill no lugar")
		local built = Shim.Build(plain, plot, index, { House = 1 + index % 4, Fence = index % 4, Farm = 1, Pistons = {} })
		local base = plot:FindFirstChild("Anchors").CFrame
		t.check(built:FindFirstChild("NameSign") == nil, label .. ": nenhuma peça em cima da base (o nome do dono é da tela)")
		-- a esteira
		local tread = built:FindFirstChild("Treadmill")
		t.check(tread ~= nil, label .. ": Treadmill")
		local spot = plot:FindFirstChild("Anchors"):FindFirstChild("Treadmill").CFrame
		t.check(near(spot.Position, SPOT.Position) and near(spot.RightVector, SPOT.RightVector) and near(spot.UpVector, V3.yAxis),
			label .. ": âncora no lugar, no giro e na altura do Config")
		t.check(spot.Position.Z > Config.Map.PlotDepth / 2 and -spot.RightVector.Z > 0.8, label .. ": do lado de fora do muro, o painel para a praça")
		local frame = base * spot
		local belt = tread and tread:FindFirstChild("Belt")
		local console = tread and tread:FindFirstChild("Console")
		t.check(belt and belt.CanCollide and belt.CanQuery and belt.Transparency == 0, label .. ": lona sólida")
		t.check(console and console.CanCollide and console.CanQuery, label .. ": painel sólido")
		if belt and console then
			local rel = frame:ToObjectSpace(belt.CFrame).Position
			t.check(math.abs(rel.Y + belt.Size.Y / 2 - T.Belt.Top) < EPS, label .. ": o topo da lona em Belt.Top")
			t.check(math.abs(rel.X - belt.Size.X / 2 - T.Belt.X0) < EPS and math.abs(rel.X + belt.Size.X / 2 - T.Belt.X1) < EPS,
				label .. ": a lona de X0 a X1")
			t.check(math.abs(belt.Size.Z / 2 - T.Belt.Half) < EPS and math.abs(rel.Z) < EPS, label .. ": largura da lona")
			local point = console:FindFirstChild("SignPoint")
			t.check(point ~= nil and point:IsA("Attachment"), label .. ": SignPoint no painel")
			if point then
				local p = frame:ToObjectSpace(console.CFrame * point.CFrame).Position
				t.check(near(p, V3.new(T.SignPoint[1], T.SignPoint[2], 0)), label .. ": SignPoint no lugar " .. tostring(p))
			end
			checkScreen(tread, frame, label)
		end
		-- a esteira inteira em cima do palco (Under.Pads diz onde ele fica), e nada enterrado nele nem no ar
		local pad = Config.Terrain.Under.Pads[#Config.Terrain.Under.Pads]
		local stage = V3.new(pad.U, 0, pad.W)
		for _, part in Shim.Parts(tread) do
			local rel = base:ToObjectSpace(part.CFrame).Position
			local reach = V3.new(part.Size.X, 0, part.Size.Z).Magnitude / 2
			t.check((V3.new(rel.X, 0, rel.Z) - stage).Magnitude + reach <= pad.SizeU / 2, label .. ": " .. part.Name .. " em cima do palco")
			t.check(rel.Y + part.Size.Magnitude / 2 > T.Up, label .. ": " .. part.Name .. " acima do tampo do palco")
		end
		for _, part in Shim.Parts(tread) do
			if part.Name ~= "Belt" and part.Name ~= "Console" then
				t.check(not part.CanCollide and not part.CanQuery and not part.CanTouch, label .. ": enfeite da esteira " .. part.Name)
			end
		end
		-- a farm em blocos continua como sempre (sem modelo: sem atributos de peça que se mexe)
		local machine = built:FindFirstChild("FarmMachine1")
		t.check(machine and machine:FindFirstChild("Body") and machine:FindFirstChild("Base"), label .. ": a máquina em blocos")
		t.check(machine and machine:GetAttribute("Spin") == nil and machine:FindFirstChild("Model3D") == nil, label .. ": sem modelo, sem Spin")
		built:Destroy()
	end
	-- o lugar antigo (sem a âncora Treadmill): a esteira no lugar do Config
	do
		local plot = plotModel(3)
		local att = plot:FindFirstChild("Anchors"):FindFirstChild("Treadmill")
		att.Parent = nil
		local built = Shim.Build(plain, plot, 3, { House = 2, Fence = 1, Farm = 1, Pistons = {} })
		local belt = built:FindFirstChild("Treadmill") and built.Treadmill:FindFirstChild("Belt")
		local base = plot:FindFirstChild("Anchors").CFrame
		local rel = belt and (base * SPOT):ToObjectSpace(belt.CFrame)
		t.check(rel ~= nil and math.abs(rel.Position.Z) < EPS and math.abs(rel.Position.X - (T.Belt.X0 + T.Belt.X1) / 2) < EPS
			and math.abs(rel.Position.Y + belt.Size.Y / 2 - T.Belt.Top) < EPS and near(rel.RightVector, V3.xAxis),
			"sem a âncora Treadmill: a esteira no At, no Yaw e no Up do Config.PlotLook.Treadmill")
		att.Parent = plot:FindFirstChild("Anchors")
		built:Destroy()
	end

	---------------------------------------------------------------- com os modelos do Blender (falsos)
	local models = roblox.Instance.new("Folder")
	models.Name = "Models3D"
	local ARRIVE = CF.new(-40, 7, 12) * CF.Angles(0, math.rad(-35), 0) -- onde o asset chega (o Models.Prepare mexe)
	local function fake(name: string, parts: { { any } })
		local m = roblox.Instance.new("Model")
		m.Name = name
		for _, spec in parts do
			local part = roblox.Instance.new("Part")
			part.Name = spec[1]
			part.Size = V3.new(1, 1, 1)
			part.CFrame = ARRIVE * spec[2]
			part.Anchored = false
			part.CanCollide = true
			part.Parent = m
		end
		m.Parent = models
	end
	local function p3(v: { number }): any
		return V3.new(v[1], v[2], v[3])
	end
	local roloAt, notaAt = p3(M.Moving.Rolo.Point), p3(M.Moving.Nota.Point)
	local BODY_AT = CF.new(0, 1.7, 0.4)
	fake("Farm", {
		{ "Pivot", CF.identity },
		{ "Corpo_3A3E4A", BODY_AT },
		{ "Rolo_2E9E5A", CF.new(roloAt + V3.new(0, 0, 0.6)) },
		{ "Rolo_FFC43A_Metal", CF.new(roloAt - V3.new(0, 0, 0.6)) },
		{ "Nota_60AA56", CF.new(notaAt + p3(M.Moving.Nota.Axis) * 0.3) },
	})
	local POST_AT, LEAF_AT = CF.new(-29.5, 1.5, 0), CF.new(-2, 1.5, 34)
	local LEAF_E = CF.new(-2, 0, 0) -- a folha da esquerda, no frame do portão
	for n = 1, 3 do
		local parts = {
			{ "Pivot", CF.identity },
			{ "Poste_B48456", POST_AT },
			{ "Portao_966640", LEAF_AT },
			{ "Portao_FFC430_Metal", CF.new(0, 1.8, 34.2) },
		}
		if n == 2 then
			table.insert(parts, { "Tela_A0A8B2_DiamondPlate", CF.new(29.5, 6, 0) })
			table.insert(parts, { "Portao_A0A8B2_DiamondPlate", CF.new(2, 6, 34) }) -- a tela do portão
		end
		fake("Cerca" .. n, parts)
		if n ~= 2 then -- o alambrado fica sem o Portao2: as folhas em blocos no lugar
			fake("Portao" .. n, { { "Pivot", CF.identity }, { "FolhaE_BC8654", LEAF_E }, { "FolhaD_BC8654", LEAF_E:Inverse() }, { "FolhaD_A0A8B2_DiamondPlate", CF.new(2, 1, 0) },
				{ "PertoCadeado_FFC83D_Metal", CF.new(0, 1.5, 0.4) }, { "PertoArgola_CED4E0_Metal", CF.new(0, 2, 0.4) } })
		end
	end
	local LONA_AT = CF.new(0.4, T.Belt.Top - 0.05, 0)
	fake("Esteira1", { { "Pivot", CF.identity }, { "Lona_282A34", LONA_AT }, { "Tela_3CBEFF_Neon", CF.new(T.Belt.X0 - 0.3, 3.8, 0) } })
	local withModels = Shim.Load(sources, models)

	local function modelParts(inst: any, label: string)
		for _, part in Shim.Parts(inst) do
			t.check(not part.CanCollide and not part.CanQuery and not part.CanTouch and part.Anchored,
				label .. ": peça do modelo " .. part.Name .. " sem colisão, sem consulta, ancorada")
		end
	end

	for index, levels in { [2] = { Fence = 1, Farm = 10 }, [5] = { Fence = 2, Farm = 5 }, [7] = { Fence = 3, Farm = 1 } } do
		local plot = plotModel(index)
		local label = ("terreno %d com modelos (cercado %d, farm %d)"):format(index, levels.Fence, levels.Farm)
		local built = Shim.Build(withModels, plot, index, { House = 2, Fence = levels.Fence, Farm = levels.Farm, Pistons = { Ferro = 1 } })
		local base = plot:FindFirstChild("Anchors").CFrame
		local farm = local3(plot, "Farm")
		-- a Farm: uma âncora do mapa por máquina
		local count = 0
		for k = 1, 3 do
			local machine = built:FindFirstChild("FarmMachine" .. k)
			if not machine then
				continue
			end
			count += 1
			local z = farm.Z + ({ 0, -1, 1 })[k] * Look.FarmSpacing
			local frame = base * CF.new(farm.X, 0, z)
			local where = label .. ", máquina " .. k
			local clone = machine:FindFirstChild("Model3D")
			t.check(clone ~= nil and clone:IsA("Model"), where .. ": o clone Model3D")
			local ghost = machine:FindFirstChild("Anchor")
			t.check(ghost and ghost:IsA("BasePart") and near(ghost.CFrame.Position, frame.Position) and ghost.Transparency >= 1
				and not ghost.CanCollide and not ghost.CanQuery and not ghost.CanTouch, where .. ": a peça fantasma Anchor no frame")
			if clone then
				t.check(clone:FindFirstChild("Pivot", true) == nil, where .. ": a Pivot sai")
				modelParts(clone, where)
				local body = clone:FindFirstChild("Corpo_3A3E4A", true)
				t.check(body and near(frame:ToObjectSpace(body.CFrame).Position, BODY_AT.Position), where .. ": o modelo no frame da máquina")
				for name, mv in M.Moving do
					local point = machine:GetAttribute("Pivot_" .. name)
					t.check(point ~= nil and near(point, p3(mv.Point)), where .. ": Pivot_" .. name)
					local axis = machine:GetAttribute("Axis_" .. name)
					t.check(axis ~= nil and near(axis, p3(mv.Axis).Unit), where .. ": Axis_" .. name)
					local group = clone:FindFirstChild(name)
					t.check(group ~= nil and group:IsA("Model"), where .. ": o Model " .. name .. " no clone")
					if group then
						local pivot = group.WorldPivot
						t.check(near(pivot.Position, frame:PointToWorldSpace(p3(mv.Point))), where .. ": pivô de " .. name .. " no ponto")
						t.check(near(pivot.UpVector, frame:VectorToWorldSpace(p3(mv.Axis).Unit)), where .. ": UpVector de " .. name .. " no eixo")
						for _, part in group:GetChildren() do
							t.check(string.sub(part.Name, 1, #name + 1) == name .. "_", where .. ": só peças " .. name .. "_ no Model")
						end
					end
				end
				t.eq(#clone:FindFirstChild("Rolo"):GetChildren(), 2, where .. ": as duas peças do Rolo")
				t.eq(machine:GetAttribute("Spin"), M.Spin, where .. ": Spin")
				t.eq(machine:GetAttribute("Print"), M.Print, where .. ": Print")
			end
			local structure = 0
			for _, part in machine:GetChildren() do
				if part:IsA("BasePart") and part.Name ~= "Anchor" then
					structure += 1
					t.check(part.Name == "Base" or part.Name == "Body", where .. ": enfeite em blocos que ficou: " .. part.Name)
					t.check(part.CanCollide and part.CanQuery and math.abs(part.Transparency - hidden) < EPS and not part.CastShadow,
						where .. ": " .. part.Name .. " colidindo, quase invisível")
					t.check(not seeThrough(part), where .. ": " .. part.Name .. " segura golpe e tiro")
				end
			end
			t.eq(structure, 2, where .. ": a base e o corpo em blocos")
		end
		t.eq(count, if levels.Farm >= 10 then 3 elseif levels.Farm >= 5 then 2 else 1, label .. ": máquinas")
		-- a cerca
		local fence = built:FindFirstChild("Fence")
		local gate = built:FindFirstChild("Gate")
		local decor = fence and fence:FindFirstChild("Cerca" .. levels.Fence)
		t.check(decor ~= nil, label .. ": o modelo da cerca entrou")
		t.check(gate and gate.CanCollide and gate.CanQuery and gate.Transparency >= 1 and gate:GetAttribute("GatePlot") == index,
			label .. ": o Gate invisível, sólido, com GatePlot")
		t.check(gate and not seeThrough(gate), label .. ": o portão segura golpe e tiro")
		t.eq(gate and gate:GetAttribute("Level"), levels.Fence, label .. ": o cercado no Gate (a tela escolhe a batida e o som por ele)")
		t.check(decor == nil or decor:FindFirstChild("Portao_966640", true) == nil, label .. ": o portão desenhado na cerca saiu")
		local skin = gate and gate:FindFirstChild("Portao" .. levels.Fence)
		local sides = {}
		if levels.Fence == 2 then
			t.check(skin == nil, label .. ": sem o Portao2, as folhas em blocos")
			for _, child in gate:GetChildren() do
				t.check(not child.CanCollide and not child.CanQuery and not child.CanTouch and child.Anchored, label .. ": folha sem colisão")
				local leaf = child:GetAttribute("Leaf")
				sides[leaf or "sem"] = (sides[leaf or "sem"] or 0) + 1
				local x = base:ToObjectSpace(child.CFrame).X
				t.check((leaf ~= "FolhaE" or x < 0.7) and (leaf ~= "FolhaD" or x > 0), label .. ": " .. child.Name .. " na folha certa")
			end
			t.check(sides.sem == nil and sides.FolhaE == sides.FolhaD + 1 and sides.Cadeado == 2 and sides.Argola == 1, label .. ": toda peça sabe de que folha é (a trava vai com a da esquerda)")
		else
			t.check(skin ~= nil and #gate:GetChildren() == 1, label .. ": só o modelo das folhas no Gate")
			modelParts(skin, label)
			local leaf = skin and skin:FindFirstChild("FolhaE_BC8654", true)
			t.check(leaf and near(gate.CFrame:ToObjectSpace(leaf.CFrame).Position, V3.new(LEAF_E.X, -gate.Size.Y / 2, 0)), label .. ": o modelo no frame do portão")
			local clear = skin and skin:FindFirstChild("FolhaD_A0A8B2_DiamondPlate", true)
			t.check(clear and near(V3.new(clear.Transparency, 0, 0), V3.new(Look.Fence[levels.Fence].MeshAlpha or 0, 0, 0)), label .. ": a tela do portão como a da cerca")
		end
		modelParts(decor, label)
		if levels.Fence == 2 then
			local tela = decor and decor:FindFirstChild("Tela_A0A8B2_DiamondPlate", true)
			t.check(tela and math.abs(tela.Transparency - Look.Fence[2].MeshAlpha) < EPS, label .. ": a tela translúcida")
			for _, child in gate:GetChildren() do
				t.check(child.Name ~= "GateMesh" or math.abs(child.Transparency - Look.Fence[2].MeshAlpha) < EPS, label .. ": a tela do portão translúcida")
			end
		end
		local lights = 0
		for _, d in fence:GetDescendants() do
			if d:IsA("PointLight") then
				lights += 1
				t.check(d.Parent.Transparency >= 1 and not d.Parent.CanCollide and not d.Parent.CanQuery, label .. ": a luz sem peça que apareça")
			end
		end
		t.eq(lights, if levels.Fence == 3 then 2 else 0, label .. ": as luzes dos lampiões do portão")
		-- a esteira
		local tread = built:FindFirstChild("Treadmill")
		local frame = base * plot:FindFirstChild("Anchors"):FindFirstChild("Treadmill").CFrame
		local esteira = tread and tread:FindFirstChild("Esteira1")
		t.check(esteira ~= nil, label .. ": a Esteira1 (nível 0) entrou")
		t.eq(esteira and esteira:GetAttribute("Stage"), 1, label .. ": o Stage no modelo")
		if esteira then
			modelParts(esteira, label)
			local lona = esteira:FindFirstChild("Lona_282A34", true)
			t.check(lona and near(frame:ToObjectSpace(lona.CFrame).Position, LONA_AT.Position), label .. ": a esteira no frame dela")
		end
		local solid, bodies = 0, 0
		for _, part in tread and tread:GetChildren() or {} do
			if part:IsA("BasePart") and part.Name ~= "ScreenBoard" then -- a placa da tela (invisível) fica: checkScreen
				t.check(part.Name == "Belt" or part.Name == "Console" or part.Name == "Body", label .. ": enfeite em blocos da esteira que ficou: " .. part.Name)
				t.check(part.CanCollide and part.CanQuery and math.abs(part.Transparency - hidden) < EPS, label .. ": " .. part.Name .. " colidindo, quase invisível")
				if part.Name == "Body" then
					bodies += 1
				else
					solid += 1
				end
			end
		end
		t.eq(solid, 2, label .. ": a lona e o painel em blocos")
		t.eq(bodies, #Config.PlotLook.Treadmill.Bodies[1], label .. ": o corpo da esteira não se atravessa")
		t.check(tread and tread:FindFirstChild("Console") and tread.Console:FindFirstChild("SignPoint") ~= nil, label .. ": o SignPoint ficou")
		if tread then
			checkScreen(tread, frame, label .. " (com a Esteira1)")
		end
		t.check(built:FindFirstChild("Mint") == nil, label .. ": sem a Maquina<n> no grupo, ficam as máquinas pequenas")
		built:Destroy()
	end

	---------------------------------------------------------------- a máquina de dinheiro grande (Maquina1 a 15), uma por base
	local STAGES = Look.Mint.Stages
	for n = 1, #STAGES do
		fake("Maquina" .. n, { { "Pivot", CF.identity }, { "Corpo_3A3E4A", CF.new(0, 3, 1) }, { "Nota_4AC860", CF.new(p3(STAGES[n].Slot)) }, { "Perto_FFC43A", CF.new(1, 1, 1) } })
	end
	local big, module = Shim.Load(sources, models)
	local HomeOf, Layout = module("Config").Home, module("HomeLayout")
	-- com a casa por dentro (HomeOf.On) ela fica no salão, menor; sem, no quintal, como sempre foi
	local function mint(index: number, over: any, stage: number, what: string): any
		local plot = plotModel(index)
		local data = { House = 2, Fence = 1, Farm = 1, Pistons = {} }
		for k, v in over do
			data[k] = v
		end
		local built = Shim.Build(big, plot, index, data)
		local label = ("terreno %d, %s"):format(index, what)
		local m = built:FindFirstChild("Mint")
		t.check(m ~= nil and built:FindFirstChild("FarmMachine1") == nil, label .. ": uma máquina grande, e nenhuma pequena")
		if not m then
			return built
		end
		local at, k = local3(plot, "Farm"), 1
		local base = plot:FindFirstChild("Anchors").CFrame
		local hall = base * CF.new(0, Layout.Up, Layout.DoorZ)
		local frame = base * CF.new(at.X, 0, at.Z)
		if HomeOf.On then
			local spot = Layout.Machine
			frame, k = hall * CF.new(spot.X, 0, spot.Z) * CF.Angles(0, math.rad(spot.Yaw), 0), spot.Scale
		end
		t.check(math.abs(m:GetAttribute("Scale") - k) < EPS, label .. ": o tamanho para a tela")
		t.eq(m:GetAttribute("Level"), math.clamp(data.Farm, 1, Config.Farm.MaxLevel), label .. ": o nível para a tela")
		local anchor = m:FindFirstChild("Anchor")
		t.check(anchor and near(frame:ToObjectSpace(anchor.CFrame).Position, V3.zero) and anchor.Transparency == 1 and not anchor.CanCollide, label .. ": a Anchor no frame dela")
		local clones = {}
		for _, child in m:GetChildren() do
			if child:GetAttribute("Stage") ~= nil then
				table.insert(clones, child)
			end
		end
		t.eq(#clones, 1, label .. ": um modelo só")
		t.eq(clones[1] and clones[1].Name, "Maquina" .. stage, label .. ": o modelo")
		t.eq(clones[1] and clones[1]:GetAttribute("Stage"), stage, label .. ": o Stage")
		modelParts(clones[1], label)
		local tiny = clones[1]:FindFirstChild("Perto_FFC43A", true)
		t.check(tiny ~= nil and not tiny.CastShadow and clones[1]:FindFirstChild("Corpo_3A3E4A", true).CastShadow, label .. ": só o miúdo fica sem sombra")
		local note = clones[1]:FindFirstChild("Nota_4AC860", true)
		t.check(note and near(frame:ToObjectSpace(note.CFrame).Position, p3(STAGES[stage].Slot) * k) and near(note.Size, V3.one * k), label .. ": a nota na boca, no tamanho")
		-- as caixas que não se atravessam: as do modelo de agora, dentro do terreno e fora do caminho do portão
		local bodies = 0
		for _, part in m:GetChildren() do
			if part.Name == "Body" then
				bodies += 1
				t.check(part.CanCollide and part.CanQuery and part.Anchored and math.abs(part.Transparency - hidden) < EPS, label .. ": o corpo colide, quase invisível")
				if HomeOf.On then -- na faixa dela, que os cenários do salão deixam livre
					local p, free, half = hall:ToObjectSpace(part.CFrame).Position, Layout.Clear[4], part.Size / 2
					t.check(p.X - half.X > free.X0 and p.X + half.X < free.X1 and p.Z - half.Z > free.Z0 and p.Z + half.Z < free.Z1, label .. ": o corpo na faixa dela")
					t.check(math.abs(p.Y - half.Y) < EPS and p.Y + half.Y < Layout.Room.H, label .. ": no piso do salão, embaixo do teto")
					continue
				end
				local p = base:ToObjectSpace(part.CFrame).Position
				t.check(p.X - part.Size.X / 2 > -29.5 and p.X + part.Size.X / 2 < -4, label .. ": o corpo entre o cercado e o caminho")
				t.check(p.Z - part.Size.Z / 2 > -2.5 and p.Z + part.Size.Z / 2 < 32, label .. ": o corpo na frente da casa, antes do portão")
			end
		end
		t.eq(bodies, #STAGES[stage].Bodies, label .. ": as caixas do corpo")
		return built
	end
	-- o canto que ela deixou no quintal: um jardinzinho por casa, em cima do piso dela; o que colide são só as caixas
	do
		local corner = module("Config").PlotLook.Corner
		for _, row in corner.Houses do
			for _, item in row.Items do
				if not models:FindFirstChild(item[1]) then
					fake(item[1], { { "Pivot", CF.identity }, { "Corpo_3A3E4A", CF.new(0, 1, 0.5) }, { "Agua_46B9EB_Glass", CF.new(0, 1, 0) } })
				end
			end
		end
		for _, on in { true, false } do
			HomeOf.On = on
			for house, row in corner.Houses do
				local plot = plotModel(house)
				local built = Shim.Build(big, plot, house, { House = house, Fence = 1, Farm = 1, Pistons = {} })
				local label = ("o canto da casa %d"):format(house)
				local m = built:FindFirstChild("Corner")
				t.eq(m ~= nil, on, label .. ": só com a máquina dentro de casa")
				if m then
					local at = local3(plot, "Farm")
					local frame = plot:FindFirstChild("Anchors").CFrame * CF.new(at.X, 0, at.Z)
					local things, bodies = 0, 0
					for _, child in m:GetChildren() do
						if child.Name == "Body" then
							bodies += 1
							t.check(child.CanCollide and child.Anchored and math.abs(child.Transparency - hidden) < EPS, label .. ": a caixa colide, quase invisível")
							continue
						end
						things += 1
						local item = row.Items[things]
						t.eq(child.Name, item[1], label .. ": o modelo " .. things)
						modelParts(child, label)
						local body, water = child:FindFirstChild("Corpo_3A3E4A"), child:FindFirstChild("Agua_46B9EB_Glass")
						local want = CF.new(item[2], 0, item[3]) * CF.Angles(0, math.rad(item[4]), 0) * V3.new(0, item[5], item[5] / 2)
						t.check(near(frame:ToObjectSpace(body.CFrame).Position, want), label .. ": " .. item[1] .. " no lugar e no tamanho")
						t.check(math.abs(water.Transparency - corner.Clear.Agua) < EPS, label .. ": a água é clara")
					end
					t.eq(things, #row.Items, label .. ": tudo entrou")
					t.eq(bodies, #row.Bodies, label .. ": as caixas")
				end
				built:Destroy()
			end
		end
	end
	for _, on in { false, true } do
		HomeOf.On = on
		for level = 1, Config.Farm.MaxLevel do
			mint(1 + level % 7, { Farm = level }, level, (if on then "no salão" else "no quintal") .. ", nível " .. level):Destroy()
		end
	end
	mint(1, { Farm = 4, MintLook = 2 }, 2, "visual de um nível que já passou"):Destroy()
	mint(2, { Farm = 4, MintLook = 7 }, 4, "visual de um nível que ainda não chegou"):Destroy()
	mint(3, { Farm = 4, MintLook = 15, Stats = { Delivered = 3 } }, 4, "visual de entregas trancado"):Destroy()
	mint(4, { Farm = 4, MintLook = 15, Stats = { Delivered = 500 } }, 15, "visual de entregas aberto"):Destroy()
	-- trocar só o visual, sem refazer a base (a casa, o cercado e quem está dentro ficam como estão)
	local built = mint(5, { Farm = 3 }, 3, "antes de trocar o visual")
	local house, before = built:FindFirstChild("Casa2") or built:GetChildren()[1], #built.Mint:GetChildren()
	t.eq(big.SkinMint(built, { Farm = 3, MintLook = 1 }), true, "SkinMint troca na hora")
	local skin = built.Mint:FindFirstChild("Maquina1")
	t.check(skin ~= nil and skin:GetAttribute("Stage") == 1 and built.Mint:FindFirstChild("Maquina3") == nil, "entrou a escolhida e saiu a outra")
	t.eq(#built.Mint:GetChildren(), before - #STAGES[3].Bodies + #STAGES[1].Bodies, "nada sobra da outra")
	t.check(house.Parent == built, "o resto da base fica")
	t.eq(built.Mint:GetAttribute("Level"), 3, "a renda continua a do nível")
	t.check(near(skin:FindFirstChild("Nota_4AC860", true).Size, V3.one * Layout.Machine.Scale), "e no tamanho do salão")
	built:Destroy()

	---------------------------------------------------------------- a porta e as travas (Porta, Trava<Id>, TravaVazia); quem anima é a tela (DoorFX)
	local function lock(name: string)
		fake(name, { { "Pivot", CF.identity }, { "Haste_E2E8F0_Metal", CF.new(-0.4, 0, 0) }, { "Tambor_888C98_Metal", CF.new(-4.4, 0, 0) }, { "Luz_3CFF6E_Neon", CF.new(2.58, 0, 0.5) } })
	end
	fake("Porta", { { "Pivot", CF.identity }, { "Cor_C8C8CC", CF.identity }, { "CorEscura_96969C", CF.new(0.9, 1.4, 0.2) }, { "Ouro_FFC83D_Metal", CF.new(1.6, 0, 0.4) } })
	lock("TravaFerro")
	lock("TravaAco")
	lock("TravaBlindado")
	fake("TravaVazia", { { "Pivot", CF.identity }, { "Luz_FF463C_Neon", CF.new(2.56, 0, -0.4) } })
	local dressed = Shim.Load(sources, models)
	local function skins(inst: any): { [number]: any }
		local list = {}
		for _, child in inst:GetChildren() do
			local slot = child:GetAttribute("Slot")
			if slot ~= nil then
				t.check(list[slot] == nil, "uma trava por vaga")
				list[slot] = child
			end
		end
		return list
	end
	local function toHex(part: any): string
		local c3 = part.Color
		return ("%02X%02X%02X"):format(math.round(c3.R * 255), math.round(c3.G * 255), math.round(c3.B * 255))
	end
	local function near3(a: any, rgb: { number }, k: number): boolean
		local c3 = a.Color
		return math.abs(c3.R * 255 - rgb[1] * k) < 1.01 and math.abs(c3.G * 255 - rgb[2] * k) < 1.01 and math.abs(c3.B * 255 - rgb[3] * k) < 1.01
	end
	for lv = 1, 4 do
		local slots = Config.House[lv].Slots
		local plot = plotModel(lv)
		local at = plot:FindFirstChild("Anchors").CFrame
		local label = "casa " .. lv .. " com a porta em 3D"
		local b = Shim.Build(dressed, plot, lv, { House = lv, Fence = 1, Farm = 1, Pistons = { Ferro = 1, Blindado = 1 } })
		local door, porta = b:FindFirstChild("Door"), b:FindFirstChild("Porta")
		t.check(door and door.Transparency == 1 and door.CanCollide and #door:GetChildren() == 0, label .. ": a peça Door fica invisível e continua segurando, sem enfeites")
		t.check(porta ~= nil and near(porta.WorldPivot.Position, door.CFrame.Position), label .. ": o modelo no lugar da porta")
		if porta then
			modelParts(porta, label)
			t.check(near3(porta:FindFirstChild("Cor_C8C8CC", true), Look.House[lv].Door, 1), label .. ": a porta na cor da casa, " .. toHex(porta:FindFirstChild("Cor_C8C8CC", true)))
			t.check(near3(porta:FindFirstChild("CorEscura_96969C", true), Look.House[lv].Door, 0.78), label .. ": as almofadas mais escuras")
			t.eq(toHex(porta:FindFirstChild("Ouro_FFC83D_Metal", true)), toHex(roblox.Instance.new("Part")), label .. ": o ouro fica como o Models pinta")
		end
		t.check(b:FindFirstChild("Locks") == nil, label .. ": sem os blocos das travas")
		local list = skins(b)
		local want = { "Blindado", "Ferro" } -- as melhores primeiro (embaixo)
		for k = 1, slots do
			local root = b:FindFirstChild("Piston" .. k)
			if want[k] then
				local skin = list[k]
				t.check(root ~= nil and root.Transparency == 1 and #root:GetChildren() == 0, label .. ": a raiz da trava, sem a haste em blocos")
				t.eq(skin and skin.Name, "Trava" .. want[k], label .. ": o modelo da vaga " .. k)
				t.eq(skin and skin:GetAttribute("PistonId"), root and root:GetAttribute("PistonId"), label .. ": o PistonId")
				if skin and root then
					modelParts(skin, label)
					local p, r3 = at:ToObjectSpace(skin.WorldPivot).Position, at:ToObjectSpace(root.CFrame).Position
					t.check(math.abs(p.Y - r3.Y) < EPS and math.abs(p.Z - r3.Z) < EPS and math.abs(p.X - at:ToObjectSpace(door.CFrame).Position.X) < EPS,
						label .. ": o frame da trava no meio da porta, na altura e na frente da haste")
				end
			else
				t.check(root == nil and list[k] == nil, label .. ": vaga " .. k .. " vazia")
			end
		end
		local empty = 0
		for _, child in b:GetChildren() do
			if child.Name == "TravaVazia" then
				empty += 1
				modelParts(child, label)
			end
		end
		t.eq(empty, math.max(0, slots - #want), label .. ": um encaixe vazio em cada vaga livre")
		b:Destroy()
	end
	-- só um dos modelos chegou: as outras vagas ficam em blocos, com a placa das luzes
	do
		for _, name in { "TravaAco", "TravaVazia" } do
			models:FindFirstChild(name).Parent = nil
		end
		local b = Shim.Build(dressed, plotModel(5), 5, { House = 3, Fence = 1, Farm = 1, Pistons = { Ferro = 1, Aco = 1 } })
		local list = skins(b)
		local locks = b:FindFirstChild("Locks")
		t.check(list[1] == nil and list[2] ~= nil and list[2].Name == "TravaFerro", "sem o modelo do aço: só a de ferro em 3D")
		t.check(b.Piston1:FindFirstChild("Rod") ~= nil and b.Piston2:FindFirstChild("Rod") == nil, "a de aço continua em blocos")
		t.check(locks ~= nil and locks:FindFirstChild("Barrel") ~= nil and locks:FindFirstChild("SlotPlate") ~= nil, "e a placa das luzes fica")
		b:Destroy()
	end
end
