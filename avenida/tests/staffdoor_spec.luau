--[[
	A porta da sala das câmeras: o StaffDoor DE VERDADE num mundo de mentira (tools/preview/telacao: as peças e o relógio).
	- a folha escancara de supetão, treme, fecha e acaba exatamente onde começou; na volta dele abre devagar, sem luz e sem tranco na tela;
	- abre para DENTRO da loja nos dois lados da avenida, no modelo e na versão em blocos (que não sabe da dobradiça);
	- a luz de cima pisca e volta à cor dela; com "menos movimento" fica acesa parada; de longe, nada; e o laço some quando acaba;
	- dois avisos seguidos não dão salto na folha;
	- a porta da rua, por dentro da casa: aparece por cima da parede com as cores daquele nível, abre para a sala, fecha e some; só no salão do aviso.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

local CFrame, Vector3 = roblox.CFrame, roblox.Vector3
local PATH = "avenida/src/StarterPlayer/StarterPlayerScripts/StaffDoor.luau"

return function(t)
	local kit = luau.load(t.readFile("avenida/tools/preview/telacao.luau"), { debugName = "telacao" })()
	local Instance, signal, Node = kit.Instance, kit.signal, kit.Node
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local D = Config.StaffDoor

	-- side = -1: a loja do lado -Z da avenida (a de verdade): a parede do fundo em Z = -105 e a loja para +Z; side = 1, o contrário
	local function World(side: number, blocks: boolean?): any
		local w: any = { now = 100, sounds = {}, puffs = {}, shakes = 0, still = false, space = Instance.new("Folder"), eye = Vector3.new(979, 8, side * 80) }
		local frames = signal()
		function Node:PivotTo(cf: any)
			if rawget(self, "class") == "Part" then
				self.CFrame = cf
			else
				self.at = cf
			end
		end
		function Node:GetPivot(): any
			return if rawget(self, "class") == "Part" then self.CFrame else self.at or self.WorldPivot
		end
		function Node:IsDescendantOf(other: any): boolean
			local up = self.Parent
			while up do
				if up == other then
					return true
				end
				up = up.Parent
			end
			return false
		end
		function Node:FindFirstChild(name: string, deep: boolean?): any
			for _, kid in if deep then self:GetDescendants() else self:GetChildren() do
				if kid.Name == name then
					return kid
				end
			end
			return nil
		end
		local function part(name: string, parent: any, cf: any, size: any): any
			local p = Instance.new("Part")
			p.Name, p.CFrame, p.Size, p.Parent = name, cf, size, parent
			return p
		end
		local shop = Instance.new("Model")
		shop.Name, shop.Parent = "Eletronicos", w.space
		w.back = part("BackDoor", shop, CFrame.new(979, 7.3, side * 107.2), Vector3.new(10, 14, 0.8))
		local home = Instance.new("Model")
		home.Name, home.Parent = "PortaReforco", shop
		local anchor = part("Anchor", home, CFrame.new(979, 0.2, side * 105) * CFrame.Angles(0, if side > 0 then 0 else math.pi, 0), Vector3.one)
		if blocks then
			w.leaf = part("Folha", home, CFrame.new(979, 3.8, side * 104.66), Vector3.new(4.5, 6.9, 0.3))
		else
			w.leaf = Instance.new("Model")
			w.leaf.Name, w.leaf.Parent = "Folha", home
			w.leaf.at = anchor.CFrame * CFrame.new(2.3, 0, -0.34) -- (o Swaps põe o pivô na dobradiça)
		end
		w.lamp = part("Luz_FF3B4E", home, anchor.CFrame * CFrame.new(0, 8.3, -0.34), Vector3.one)
		w.lamp.Color = roblox.Color3.fromRGB(255, 59, 78)
		-- onde está a borda solta da folha
		function w.tip(): any
			return if blocks then (w.leaf.CFrame * CFrame.new(if side > 0 then -2.25 else 2.25, 0, 0)).Position else (w.leaf.at * CFrame.new(-4.5, 3, 0)).Position
		end
		local env: any = setmetatable({
			script = { Parent = { WaitForChild = function(_, k) return k end } },
			game = { GetService = function(_, service)
				return ({ Workspace = w.space, RunService = { PreRender = frames }, ReplicatedStorage = { WaitForChild = function() return { WaitForChild = function(_, k) return k end } end } } :: any)[service]
			end },
			require = function(name: string): any
				return ({
					Config = Config, Juice = { Shake = function() w.shakes += 1 end },
					FX = {
						Sound = function(sound) table.insert(w.sounds, { sound, w.now }) end, Puff = function(cf) table.insert(w.puffs, cf) end,
						Folder = function() return w.space end,
					},
					HomeInside = {
						Cover = function(name, parts)
							w.mask, w.cover = name, #parts
							return function() w.mask = nil end
						end,
						Now = function() return w.house end, Level = function() return w.level end, Frame = function() return w.hall end },
					SceneKit = { Still = function() return w.still end, Low = function() return false end, Body = function() return {}, { Position = Vector3.new(979, 3, side * 90) } end },
				} :: any)[name]
			end,
			os = { clock = function() return w.now end },
			Instance = Instance, CFrame = CFrame, Vector3 = Vector3, Color3 = roblox.Color3, Enum = roblox.Enum,
		}, { __index = getfenv() })
		w.Door = luau.load(luau.compile(t.readFile(PATH)), { debugName = "StaffDoor", environment = env })()
		w.space.CurrentCamera = { CFrame = CFrame.new(w.eye) }
		w.frames = frames
		function w.run(seconds: number, each: (() -> ())?)
			for _ = 1, math.round(seconds * 60) do
				w.now += 1 / 60
				frames:Fire(1 / 60)
				if each then
					each()
				end
			end
		end
		return w
	end

	-- a curva
	local w = World(-1)
	local A = w.Door.Angle
	t.eq(A(0, false), 0); t.check(A(D.Fast, false) > 0.99, "escancara em " .. D.Fast)
	t.check(A(D.Fast + 0.1, false) < 0.99 and A(D.Hold - 0.05, false) > 0.97, "treme e assenta")
	t.check(A(D.Hold + D.Close - 0.01, false) < 0.08 and A(D.Hold + D.Close + D.Settle, false) == 0, "fecha")
	t.check(A(D.Slow / 2, true) > 0.45 and A(D.Slow / 2, true) < 0.55 and A(D.Slow, true) == 1, "na volta, devagar")
	for _, out in { true, false } do
		local before, most = 0, 0
		for k = 1, 60 * 3 do
			local now = A(k / 60, out)
			t.check(now >= -1e-6 and now <= 1.001, "nunca passa do fim nem da parede")
			most = math.max(most, math.abs(now - before)); before = now
		end
		t.check(most < 0.25, ("sem salto (%.2f)"):format(most))
	end

	for _, side in { -1, 1 } do
		for _, blocks in { false, true } do
			local what = (if side < 0 then "lado -Z" else "lado +Z") .. (if blocks then ", em blocos" else ", modelo")
			w = World(side, blocks)
			local shut = w.tip()
			w.Door.Open(w.back, false)
			t.eq(#w.sounds, 1, what .. ": a pancada"); t.eq(w.shakes, 1); t.eq(#w.puffs, 1)
			t.check(w.puffs[1].LookVector.Z * side < -0.9, what .. ": a poeira voa para dentro da loja")
			w.run(0.4)
			local open = w.tip()
			t.check((open.Z - shut.Z) * side < -3.5, ("%s: a folha abre para dentro da loja (%.1f)"):format(what, open.Z - shut.Z))
			t.check((shut - open).Magnitude > 5, what .. ": escancarada")
			local lit = 0
			w.run(1, function()
				lit += if w.lamp.Material == roblox.Enum.Material.Neon then 1 else 0
			end)
			t.check(lit > 25 and lit < 50, ("%s: a luz pisca (%d quadros de 60)"):format(what, lit))
			w.run(3)
			t.check((w.tip() - shut).Magnitude < 0.01, what .. ": fechada, exatamente onde estava")
			t.eq(#w.sounds, 2, what .. ": o tranco de quando fecha")
			t.check(w.lamp.Material ~= roblox.Enum.Material.Neon and w.lamp.Color == roblox.Color3.fromRGB(255, 59, 78), what .. ": a luz apagou")
		end
	end

	-- a volta: sem luz, sem tranco na tela
	w = World(-1)
	local shut = w.tip()
	w.Door.Open(w.back, true)
	t.eq(w.shakes, 0); t.eq(#w.sounds, 0)
	w.run(0.6, function()
		t.check(w.lamp.Material ~= roblox.Enum.Material.Neon, "na volta a luz não acende")
	end)
	t.check((w.tip() - shut).Magnitude > 5)
	-- no meio disso a câmera chama outro: vira a de supetão, sem salto
	local before, most = w.tip(), 0
	w.Door.Open(w.back, false)
	w.run(4, function()
		most = math.max(most, (w.tip() - before).Magnitude); before = w.tip()
	end)
	t.check(most < 1.6, ("dois avisos seguidos, sem salto (%.2f studs num quadro)"):format(most))
	t.check((w.tip() - shut).Magnitude < 0.01)

	-- menos movimento: a luz acesa, parada; de longe: nada; loja sem essa porta: nada
	w = World(-1); w.still = true
	w.Door.Open(w.back, false)
	t.eq(w.shakes, 0, "menos movimento: não treme")
	local lit = 0
	w.run(1, function() lit += if w.lamp.Material == roblox.Enum.Material.Neon then 1 else 0 end)
	t.eq(lit, 60)
	w = World(-1); w.space.CurrentCamera = { CFrame = CFrame.new(0, 8, 0) }
	w.Door.Open(w.back, false); w.run(0.3)
	t.check(#w.sounds == 0 and (w.tip() - shut).Magnitude < 0.01, "de longe ninguém vê")
	w = World(-1); w.space:FindFirstChild("Eletronicos"):FindFirstChild("PortaReforco").Parent = nil
	w.Door.Open(w.back, false); w.Door.Open(nil, false)

	-- a da rua, por dentro da casa: o salão virado para qualquer lado, em cima do terreno
	for level, look in D.Home.Looks do
		w = World(-1)
		w.house, w.level, w.hall = 3, level, CFrame.new(40, 260, -150) * CFrame.Angles(0, math.rad(37), 0)
		local mat = (w.hall * CFrame.new(0, 0, -3)).Position
		w.Door.Home(mat, false)
		local home = w.space:FindFirstChild("PortaDaRua")
		local leaf = home and home:FindFirstChild("Folha")
		t.check(leaf ~= nil and #leaf:GetChildren() == 6, "a folha: o miolo, quatro almofadas e a maçaneta")
		if not leaf then
			continue
		end
		local function tip(): any -- a borda solta, no quadro do salão
			return w.hall:PointToObjectSpace((leaf:GetPivot() * CFrame.new(-D.Home.Size[1], 3, 0)).Position)
		end
		local shut = tip()
		t.check(math.abs(shut.X + D.Home.Size[1] / 2) < 0.01 and shut.Z < 0 and shut.Z > -0.8, "fechada, cobre a porta pintada na parede")
		local slab, plate = leaf:GetChildren()[1], home:FindFirstChildOfClass("Part")
		t.check(slab.Color == roblox.Color3.fromRGB(look.Leaf[1], look.Leaf[2], look.Leaf[3]), "da cor da porta daquela casa")
		t.check(w.hall:PointToObjectSpace(plate.CFrame.Position).Z > w.hall:PointToObjectSpace(slab.CFrame.Position).Z + 0.15, "a luz da rua fica atrás dela")
		t.check(w.mask == "Frente_Porta" and w.cover == 7, "no lugar da pintada na parede: ela fica escondida enquanto isso")
		w.run(0.4)
		t.check(tip().Z < shut.Z - 4.5, ("abre para a sala (%.1f)"):format(tip().Z))
		w.Door.Home(mat, true)
		local count = 0
		for _, kid in w.space:GetChildren() do
			count += if kid.Name == "PortaDaRua" then 1 else 0
		end
		t.eq(count, 1, "outro aviso com ela aberta: a mesma porta")
		w.run(4)
		t.check(w.space:FindFirstChild("PortaDaRua") == nil and w.mask == nil, "fechou: some, e volta a da parede")
		w.Door.Home(mat + Vector3.new(60, 0, 0), false)
		t.eq(w.space:FindFirstChild("PortaDaRua"), nil, "o aviso de outra casa não abre esta")
		w.house, w.level, w.hall = nil, nil, nil
		w.Door.Home(mat, false)
		t.eq(w.space:FindFirstChild("PortaDaRua"), nil, "na rua ninguém vê")
	end
end
