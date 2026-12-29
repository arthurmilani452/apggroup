--[[
	HitPieces (ModuleScript em StarterPlayer > StarterPlayerScripts): desenha na tela as peças que o Shared/HitShow pede para os golpes (a lua, a estrela,
	o anel, a poeira, o raio, o passarinho, a sola). Só enfeite: ancoradas, sem colisão, só na tela deste jogador.
	  • HitPieces.Board()    um quadro de desenho: .Draw(base, peças, lugares?) põe as peças deste instante; .Clear() devolve tudo
	  • HitPieces.Has(nome)  o modelo do Blender já foi enviado (ReplicatedStorage > Models3D)?
	  • HitPieces.Count()    quantas peças estão na tela (a conferência ao vivo: nada fica para trás)
	Cada peça é o modelo do Blender (avenida/art/blender/GolpesPecas.py); enquanto ele não foi enviado, uma versão de reserva em peças simples, com os
	mesmos números. Nada é criado por quadro: cada peça é feita na primeira vez, guardada e usada de novo, e há um limite de cada uma.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local HitShow = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("HitShow"))
local FX = require(script.Parent:WaitForChild("FX"))

local HitPieces = {}

type Sub = { part: BasePart, size: Vector3, at: Vector3, turn: CFrame, square: boolean, alpha: number, wing: boolean }
type Made = { name: string, root: Instance, subs: { Sub }, moon: any? }

local LIMIT = { EstrelaPancada = 14, AnelChao = 4, PoeiraRedonda = 26, RaioChoque = 9, PassarinhoTonto = 6, SolaCarimbo = 3, Ball = 44, Block = 90, RedeVoando = 4, RedePreso = 8, BolaEspuma = 20, MacoGrana = 4 }
local MOONS = 6 -- luas de cada tipo ao mesmo tempo
local FLAT = { EstrelaPancada = true, RaioChoque = true } -- cor chapada de desenho (Neon); as luas também
local FACE = 0.9 -- o que fica de frente para a câmera chega tanto mais perto dela
local INK, DUST, DUST_LOW = { 40, 28, 56 }, { 255, 240, 214 }, { 226, 196, 150 }
local YELLOW, WHITE, CYAN = { 255, 196, 44 }, { 255, 252, 240 }, { 46, 230, 255 }
local NET, ROPE = { 243, 235, 220 }, { 255, 138, 43 }

local spare: { [string]: { Made } } = {}
local made: { [string]: number } = {}
local shown = 0

local function rgb(c: { number }): Color3
	return Color3.fromRGB(c[1], c[2], c[3])
end

function HitPieces.Has(name: string): boolean
	local list = ReplicatedStorage:FindFirstChild("Models3D")
	return list ~= nil and list:FindFirstChild(name) ~= nil
end

---------------------------------------------------------------------
-- As versões de reserva
---------------------------------------------------------------------

local function add(m: Made, size: Vector3, color: { number }, at: CFrame, round: boolean?, neon: boolean?): BasePart
	local part = FX.Block(m.root, size, color)
	if round then
		local mesh = Instance.new("SpecialMesh") -- a bola do Roblox não achata; a malha achata
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Parent = part
	end
	if neon then
		part.Material = Enum.Material.Neon
	end
	table.insert(m.subs, { part = part, size = size, at = at.Position, turn = at.Rotation, square = at.Rotation == CFrame.identity, alpha = 0, wing = false })
	return part
end

-- a lua em fitas de frente para a câmera: três camadas (contorno, cor, brilho) em pedaços curvos
local function moon(m: Made, look: any)
	local hold = FX.Block(m.root, Vector3.new(0.1, 0.1, 0.1), WHITE)
	hold.Transparency = 1
	local cuts = if look.Sweep > 200 then { 0, 0.3, 0.56, look.Belly, 1 } else { 0, look.Belly, 1 }
	local power = math.log(0.5) / math.log(look.Belly)
	local points, beams = {}, {}
	for i, u in cuts do
		local a = Instance.new("Attachment")
		a.Parent = hold
		local angle = math.rad(look.Sweep) * (1 - u)
		points[i] = { spot = a, angle = angle, wide = look.Wide * math.max(0, math.sin(math.pi * u ^ power)) ^ 0.8 }
	end
	points[#points].wide = look.Wide * 0.35
	for i = 1, #points - 1 do
		local a, b = points[i], points[i + 1]
		for k, layer in { { INK, 1, 0.17 }, { look.Main, 1, 0 }, { look.Light, 0.34, 0 } } do
			local beam = Instance.new("Beam")
			beam.Attachment0, beam.Attachment1 = a.spot, b.spot
			beam.Color = ColorSequence.new(rgb(layer[1] :: any))
			beam.FaceCamera = true
			beam.LightEmission, beam.LightInfluence = 0, 0
			beam.Segments = 8
			beam.ZOffset = k * 0.06
			beam.Parent = hold
			table.insert(beams, { beam = beam, from = a, to = b, mul = layer[2], more = layer[3] })
		end
	end
	m.moon = { hold = hold, look = look, points = points, beams = beams }
end

local function reserve(name: string): Made
	local model = Instance.new("Model")
	model.Name = "Hit" .. name
	local m: Made = { name = name, root = model, subs = {} }
	for _, look in HitShow.Moons do
		if look.Name == name then
			moon(m, look)
			return m
		end
	end
	if name == "Ball" or name == "Block" then
		add(m, Vector3.one, WHITE, CFrame.identity, name == "Ball")
	elseif name == "EstrelaPancada" then
		for i = 0, 1 do
			add(m, Vector3.new(1.62, 1.62, 0.08), INK, CFrame.new(0, 0, 0.06) * CFrame.Angles(0, 0, math.rad(45 * i + 8)))
			add(m, Vector3.new(1.36, 1.36, 0.12), YELLOW, CFrame.Angles(0, 0, math.rad(45 * i + 8)), false, true)
			add(m, Vector3.new(0.66, 0.66, 0.2), WHITE, CFrame.Angles(0, 0, math.rad(45 * i + 28)), false, true)
		end
	elseif name == "AnelChao" then
		for i = 0, 11 do
			local a = math.pi * 2 * i / 12
			add(m, Vector3.new(0.6, 0.16, 0.2), if i % 2 == 0 then DUST else DUST_LOW, CFrame.new(math.sin(a) * 1.1, 0.09, math.cos(a) * 1.1) * CFrame.Angles(0, a, 0))
		end
	elseif name == "PoeiraRedonda" then
		for i, ball in { { 0, 0.5, 0, 1 }, { -0.5, 0.34, 0.12, 0.7 }, { 0.5, 0.32, -0.1, 0.64 } } do
			add(m, Vector3.one * ball[4], if i == 1 then DUST else DUST_LOW, CFrame.new(ball[1], ball[2], ball[3]), true)
		end
	elseif name == "RaioChoque" then
		for i, line in { { 0.1, 0.72, -28 }, { -0.12, 0.02, 62 }, { -0.02, -0.72, -24 } } do
			local size = if i == 2 then 0.74 else 1.3
			local at = CFrame.new(line[1], line[2], 0) * CFrame.Angles(0, 0, math.rad(line[3]))
			add(m, Vector3.new(0.34, size, 0.06), INK, CFrame.new(0, 0, 0.05) * at)
			add(m, Vector3.new(0.2, size - 0.08, 0.1), if i == 2 then WHITE else CYAN, at, false, true)
		end
	elseif name == "PassarinhoTonto" then
		add(m, Vector3.new(0.5, 0.48, 0.66), { 255, 206, 40 }, CFrame.identity, true)
		add(m, Vector3.new(0.42, 0.4, 0.42), INK, CFrame.new(0, 0.2, -0.3), true)
		add(m, Vector3.new(0.14, 0.1, 0.26), { 255, 140, 40 }, CFrame.new(0, 0.18, -0.58))
		for side = -1, 1, 2 do
			add(m, Vector3.new(0.5, 0.07, 0.32), { 150, 92, 40 }, CFrame.new(side * 0.44, 0.2, 0.04))
			m.subs[#m.subs].wing = true
		end
	elseif name == "SolaCarimbo" then
		add(m, Vector3.new(0.74, 0.96, 0.1), { 232, 60, 52 }, CFrame.new(0, 0.36, 0), true)
		add(m, Vector3.new(0.6, 0.76, 0.1), { 232, 60, 52 }, CFrame.new(0, -0.44, 0), true)
		for _, y in { 0.6, 0.36, 0.12, -0.36, -0.58 } do
			add(m, Vector3.new(0.4, 0.07, 0.13), { 176, 30, 34 }, CFrame.new(0, y, 0))
		end
	elseif name == "RedeVoando" then -- a rede aberta, de frente para onde vai (Z): os fios cruzados, a corda em volta e os pesos
		for i = -2, 2 do
			local long = 2 * math.sqrt(1.15 ^ 2 - (i * 0.44) ^ 2)
			for turn = 0, 1 do
				add(m, Vector3.new(0.07, long, 0.05), NET, CFrame.Angles(0, 0, math.rad(45 + 90 * turn)) * CFrame.new(i * 0.44, 0, 0))
			end
		end
		for i = 1, 8 do
			local a = math.pi * 2 * i / 8
			add(m, Vector3.new(0.13, 0.92, 0.13), ROPE, CFrame.Angles(0, 0, a) * CFrame.new(1.13, 0, 0))
			add(m, Vector3.one * 0.3, INK, CFrame.Angles(0, 0, a + math.pi / 8) * CFrame.new(1.2, 0, 0), true)
		end
	elseif name == "RedePreso" then -- a rede fechada em volta das pernas: os fios em X, a corda em cima e embaixo e o nó
		for i = 1, 8 do
			local a = math.pi * 2 * i / 8
			for lean = -1, 1, 2 do
				add(m, Vector3.new(0.08, 1.95, 0.08), NET, CFrame.Angles(0, a, 0) * CFrame.new(0, 0, -0.9) * CFrame.Angles(0, 0, math.rad(24 * lean)))
			end
			for side = -1, 1, 2 do
				add(m, Vector3.new(0.76, 0.16, 0.16), ROPE, CFrame.Angles(0, a, 0) * CFrame.new(0, side * 0.86, -0.92))
			end
		end
		add(m, Vector3.new(0.4, 0.36, 0.3), ROPE, CFrame.new(0, 0.86, -1.02), true)
	elseif name == "BolaEspuma" then
		for i, ball in { { 0, 0, 0, 1 }, { 0.42, 0.24, 0.1, 0.56 }, { -0.36, 0.3, -0.14, 0.5 }, { 0.06, -0.38, 0.2, 0.52 } } do
			add(m, Vector3.one * ball[4], if i == 3 then { 214, 226, 250 } else { 250, 249, 255 }, CFrame.new(ball[1], ball[2], ball[3]), true)
		end
	elseif name == "MacoGrana" then -- o maço: as notas empilhadas e a cinta
		for i = -1, 1 do
			add(m, Vector3.new(0.66, 0.2, 1.24), if i == 0 then { 150, 224, 144 } else { 74, 176, 92 }, CFrame.new(i * 0.03, i * 0.2, 0) * CFrame.Angles(0, i * 0.08, 0))
		end
		add(m, Vector3.new(0.74, 0.66, 0.4), { 246, 227, 168 }, CFrame.identity)
	end
	return m
end

-- o modelo do Blender: cada malha com o tamanho e o lugar dela em volta da origem do desenho
local function build(name: string): Made
	local model = FX.Prop(name)
	if not model then
		return reserve(name)
	end
	local middle = model:GetBoundingBox()
	local center = HitShow.Center[name] or Vector3.zero
	local m: Made = { name = name, root = model, subs = {} }
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			local at = middle:ToObjectSpace(d.CFrame)
			local c = d.Color
			if (FLAT[name] or string.sub(name, 1, 3) == "Lua") and c.R + c.G + c.B > 0.9 then
				d.Material = Enum.Material.Neon
			end
			table.insert(m.subs, { part = d, size = d.Size, at = at.Position + center, turn = at.Rotation, square = true, alpha = d.Transparency, wing = string.sub(d.Name, 1, 3) == "Asa" })
		end
	end
	return m
end

---------------------------------------------------------------------
-- Pôr no lugar
---------------------------------------------------------------------

local function place(m: Made, cf: CFrame, size: Vector3, alpha: number, color: { number }?, flap: number?)
	local curve = m.moon
	if curve then
		local s = size.X
		local plump = math.clamp(size.Y / math.max(s, 0.01), 0.15, 1.3)
		curve.hold.CFrame = cf
		for _, p in curve.points do
			p.spot.CFrame = CFrame.Angles(0, -p.angle, 0) * CFrame.new(0, 0, -(curve.look.R - p.wide / 2) * s) * CFrame.Angles(0, math.pi, 0) -- o X do ponto segue o giro
		end
		for _, b in curve.beams do
			local bow = 4 / 3 * math.tan((b.from.angle - b.to.angle) / 4) * curve.look.R * s
			b.beam.CurveSize0, b.beam.CurveSize1 = bow, bow
			b.beam.Width0 = (b.from.wide * b.mul + b.more * math.min(1, 0.25 + b.from.wide)) * s * plump
			b.beam.Width1 = (b.to.wide * b.mul + b.more) * s * plump
			b.beam.Transparency = NumberSequence.new(alpha)
		end
		return
	end
	local mean = (size.X + size.Y + size.Z) / 3
	for _, sub in m.subs do
		local at = Vector3.new(sub.at.X * size.X, sub.at.Y * size.Y, sub.at.Z * size.Z)
		local full = if sub.square then Vector3.new(sub.size.X * size.X, sub.size.Y * size.Y, sub.size.Z * size.Z) else sub.size * mean
		if sub.wing and flap then -- a asa sobe e desce em volta do ombro
			full = Vector3.new(full.X, math.max(0.05, full.Y * math.abs(flap)), full.Z)
			at = Vector3.new(at.X, at.Y * flap, at.Z)
		end
		sub.part.Size = full
		sub.part.CFrame = cf * CFrame.new(at) * sub.turn
		sub.part.Transparency = 1 - (1 - sub.alpha) * (1 - alpha)
		if color then
			sub.part.Color = rgb(color)
		end
	end
end

local function take(name: string): Made?
	local list = spare[name]
	local m = list and table.remove(list)
	if not m then
		local n = made[name] or 0
		if n >= ((LIMIT :: any)[name] or MOONS) then
			return nil
		end
		made[name] = n + 1
		m = build(name)
	end
	local one = m :: Made
	one.root.Parent = FX.Folder()
	shown += 1
	return one
end

local function give(m: Made)
	m.root.Parent = nil
	shown -= 1
	local list = spare[m.name] or {}
	spare[m.name] = list
	table.insert(list, m)
end

export type Board = { Draw: (CFrame, { HitShow.Piece }, { [string]: CFrame }?) -> (), Clear: () -> () }

function HitPieces.Board(): Board
	local used: { [string]: { Made } } = {}
	local count: { [string]: number } = {}
	local board = {}
	function board.Draw(base: CFrame, list: { HitShow.Piece }, spots: { [string]: CFrame }?)
		table.clear(count)
		local camera = workspace.CurrentCamera
		for _, p in list do
			local where = if p.On then spots and spots[p.On] else base
			if where then
				local n = (count[p.Name] or 0) + 1
				local mine = used[p.Name]
				if not mine then
					mine = {}
					used[p.Name] = mine
				end
				local m = mine[n] or take(p.Name)
				if m then
					mine[n], count[p.Name] = m, n
					local cf = where * p.CF
					if p.Face and camera then
						local eye = camera.CFrame
						local _, _, roll = p.CF:ToEulerAnglesXYZ()
						local to = eye.Position - cf.Position
						cf = CFrame.new(cf.Position + (if to.Magnitude > FACE * 2 then to.Unit * FACE else Vector3.zero)) * eye.Rotation * CFrame.Angles(0, 0, roll)
					end
					place(m, cf, p.Size, p.Alpha, p.Color, (p :: any).Flap)
				end
			end
		end
		for name, mine in used do -- o que sobrou do quadro de antes
			for i = #mine, (count[name] or 0) + 1, -1 do
				give(table.remove(mine, i) :: Made)
			end
		end
	end
	function board.Clear()
		for _, mine in used do
			for i = #mine, 1, -1 do
				give(table.remove(mine, i) :: Made)
			end
		end
	end
	return board
end

function HitPieces.Count(): number
	return shown
end

return HitPieces
