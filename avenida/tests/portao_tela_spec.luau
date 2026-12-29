--[[
	A tela do portão (StarterPlayerScripts/GateFX de verdade, com a peça Gate, as pessoas e o relógio de mentira: tools/preview/telaportao):
	- o dono chega, as duas folhas giram para o quintal, ele passa, elas fecham e cada peça volta exatamente ao desenho; parado, nada se mexe;
	- quem está no grupo de saída também vê abrir; invasor encostado não vê nada mudar;
	- apanhou: treme e fica cedido do tanto de vida que perdeu; sarou: reto; arrombou: escancara, uma folha torta, o cadeado no chão da rua; o servidor
	  fechou: tudo no lugar;
	- longe, "menos movimento" e base refeita: direto para o fim. Nenhuma peça fica transparente.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")
local CFrame, Vector3 = roblox.CFrame, roblox.Vector3

return function(t)
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local function load(name: string): any
		return t.require("ReplicatedStorage/Shared/" .. name)
	end
	local Config, Rules = load("Config"), load("GateRules")
	local r = Config.FX.Gate
	local Tela = luau.load(t.readFile("avenida/tools/preview/telaportao.luau"), { debugName = "telaportao" })()
	local models = {}
	for _, row in serde.decode("json", t.readFile("avenida/art/blender/out/models.json")) :: any do
		models[row.name] = row
	end
	local FPS = 60

	for level = 1, 3 do
		local row = models["Portao" .. level]
		local pieces = {}
		for name, at in row.part_centers do
			pieces[name] = { pos = at, size = { 0.4, 0.4, 0.4 } }
		end
		local frame = CFrame.new(40, 0.1, -30) * CFrame.Angles(0, 0.7, 0)
		local label = "portão " .. level
		local function new(): any
			local w = Tela(t.readFile, load, { level = level, frame = frame, pieces = pieces })
			w.scan()
			w.step(1 / FPS)
			return w
		end
		-- anda de z0 a z1 (no frame do portão, em x) e devolve o mais que as folhas abriram, com o que acontece a cada quadro
		local function walk(w: any, one: any, x: number, z0: number, z1: number, speed: number, each: ((number, any) -> ())?)
			local dir = if z1 > z0 then 1 else -1
			local z = z0
			while (z1 - z) * dir > 0 do
				z += dir * speed / FPS
				one.at = frame * Vector3.new(x, 3, z)
				one.velocity = frame:VectorToWorldSpace(Vector3.new(0, 0, dir * speed))
				w.step(1 / FPS)
				if each then
					each(z, w.read())
				end
			end
			one.velocity = Vector3.new(0, 0, 0)
		end
		local function wait(w: any, seconds: number, each: ((any) -> ())?)
			for _ = 1, math.ceil(seconds * FPS) do
				w.step(1 / FPS)
				if each then
					each(w.read())
				end
			end
		end
		local function count(w: any, def: any): number
			local n = 0
			for _, s in w.sounds do
				if s.name == def.Name and math.abs(s.speed - def.Speed) < 0.1 * def.Speed and s.volume == def.Volume then
					n += 1
				end
			end
			return n
		end

		---------------------------------------------------------------- a parede invisível de cima (PlotBuilder: Sky)
		for owner, mine in { [1] = true, [7] = false } do
			local w = new()
			-- a do portão é filha dele; as dos dois lados da frente, a de um lado e a do fundo moram no cercado, ao lado do portão
			local walls = {}
			for _, name in { "Sky", "SkyFrontL", "SkyFrontR", "SkyL", "SkyBack" } do
				local home = if name == "Sky" then w.gate else w.gate.Parent
				walls[name] = setmetatable({ ClassName = "Part", Name = name, Parent = home, Kids = {}, Attributes = {}, Signals = {}, CanCollide = true, CanQuery = true }, getmetatable(w.gate))
				table.insert(home.Kids, walls[name])
			end
			w.plot.Attributes.Owner = owner
			w.scan()
			for name, sky in walls do
				local gone = mine and name ~= "SkyL" and name ~= "SkyBack"
				t.check(sky.CanCollide == not gone and sky.CanQuery == not gone, label .. ", " .. name .. if gone then ": na tela do dono ela não está lá: o toque na placa da esteira passa" else ": continua segurando")
			end
		end

		---------------------------------------------------------------- o dono chega, passa, fecha
		for _, way in { 1, -1 } do
			local w = new()
			t.check(w.read() ~= nil and w.atRest(1e-4), label .. ": nasce fechado, no desenho")
			local owner = { UserId = 1, at = frame * Vector3.new(0, 3, 30 * way) }
			w.people = { owner }
			local wide = nil
			walk(w, owner, 0, 30 * way, -30 * way, 16, function(z, now)
				if math.abs(z) < 0.3 and not wide then
					wide = math.min(math.abs(now.Left), math.abs(now.Right))
				end
			end)
			t.check(wide and wide > 60, label .. ": aberto na hora de passar (" .. tostring(wide) .. ")")
			wait(w, 1.5)
			t.check(not w.read().Open and w.atRest(1e-3), label .. ": fechou e voltou ao desenho")
			t.eq(count(w, r.Sounds.Unlock), 1, label .. ": destravou uma vez")
			t.eq(count(w, r.Sounds.Lock), 1, label .. ": trancou uma vez")
			t.eq(count(w, r.Sounds.Stop[level]) + 0, 2, label .. ": cada folha bate uma vez no batente")
			t.eq(count(w, r.Sounds.Shut[level]) + 0, 2, label .. ": e uma vez ao fechar")
			local before = w.moved
			wait(w, 1)
			t.eq(w.moved, before, label .. ": parado, nenhuma peça é mexida")
			t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
		end

		---------------------------------------------------------------- saindo da base e invasor
		do
			local w = new()
			local guest = { UserId = 9, at = frame * Vector3.new(0, 3, -20), group = Config.Plots.Groups.Exit .. "1" }
			w.people = { guest }
			local opened = 0
			walk(w, guest, 1, -20, 15, 16, function(z, now)
				if math.abs(z) < 0.5 then
					opened = math.max(opened, math.abs(now.Left))
				end
			end)
			t.check(opened > 60, label .. ": quem está dentro vê abrir para sair")
			local thief = { UserId = 9, at = frame * Vector3.new(0, 3, 20) }
			w = new()
			w.people = { thief }
			local before = w.moved
			walk(w, thief, 0, 20, 1.2, 16)
			wait(w, 2)
			t.check(w.moved == before and w.atRest(1e-4) and #w.sounds == 0, label .. ": invasor encostado: nada se mexe")
		end

		---------------------------------------------------------------- pancada, arrombamento, conserto
		do
			local w = new()
			w.people = { { UserId = 9, at = frame * Vector3.new(0, 3, 4) } }
			local max = Config.Fence[level].Gate
			local shook = 0
			w.gate:SetAttribute("HP", max * 0.5)
			wait(w, 0.4, function()
				shook = math.max(shook, (w.frameOf("FolhaE").Position).Magnitude)
			end)
			t.check(shook > 0.02 and shook < 0.8, label .. ": treme quando apanha (" .. shook .. ")")
			wait(w, 1.5)
			local sag = Rules.Sag(max * 0.5, max, r)
			local left = w.frameOf("FolhaE")
			local want = Vector3.new(math.cos(math.rad(sag)), 0, 0).X
			t.check(math.abs(left:VectorToWorldSpace(Vector3.new(1, 0, 0)).X - want) < 1e-3 and sag > 0.5, label .. ": fica cedido")
			w.gate:SetAttribute("HP", max)
			wait(w, 0.5)
			t.check(w.atRest(1e-3), label .. ": sarou, reto de novo")

			w.gate:SetAttribute("HP", 0)
			w.gate:SetAttribute("Open", true)
			local high = 0
			wait(w, 3.2, function()
				local lock = w.frameOf("PertoCadeado")
				high = math.max(high, lock.Position.Y)
			end)
			local now = w.read()
			t.check(now.Broken and math.abs(now.Left - r.Crooked) < 2 and math.abs(now.Right - Config.PlotLook.GateLeaf.Stop[level]) < 2, label .. ": escancarado")
			local up = w.frameOf("FolhaE"):VectorToWorldSpace(Vector3.new(0, 1, 0))
			local up2 = w.frameOf("FolhaD"):VectorToWorldSpace(Vector3.new(0, 1, 0))
			t.check(math.abs(math.deg(math.acos(math.clamp(up.Y, -1, 1))) - r.Tilt[level]) < 1.5 and up2.Y > 0.9999, label .. ": uma folha torta, a outra reta")
			t.check(now.Away and high > 0.5, label .. ": o cadeado voou")
			local before = w.moved
			wait(w, 1)
			t.eq(w.moved, before, label .. ": arrombado e parado, nenhuma peça é mexida")

			w.gate:SetAttribute("HP", max)
			w.gate:SetAttribute("Open", false)
			wait(w, 2.5)
			t.check(w.atRest(1e-3) and not w.read().Away, label .. ": o servidor fechou: tudo no lugar")
			t.eq(count(w, r.Sounds.Burst), 1, label .. ": um estouro só")
			t.eq(count(w, r.Sounds.Lock), 1, label .. ": e tranca uma vez")
			t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))

			-- arrombado e consertado depressa, no meio do movimento
			w.gate:SetAttribute("Open", true)
			wait(w, 0.12)
			w.gate:SetAttribute("Open", false)
			wait(w, 3)
			t.check(w.atRest(1e-3) and not w.read().Away, label .. ": consertado no meio do estouro, também volta")
			-- o dono no vão quando o servidor fecha: a folha não fecha em cima dele
			w.gate:SetAttribute("Open", true)
			wait(w, 1.5)
			w.people = { { UserId = 1, at = frame * Vector3.new(-1.5, 3, -1) } }
			w.gate:SetAttribute("Open", false)
			local least = math.huge
			wait(w, 2, function(n)
				least = math.min(least, math.abs(n.Left), math.abs(n.Right))
			end)
			t.check(least > 45, label .. ": não fecha em cima de quem está no vão (" .. least .. ")")
			w.people = {}
			wait(w, 2)
			t.check(w.atRest(1e-3), label .. ": saiu, fechou")
		end

		---------------------------------------------------------------- longe, menos movimento, base refeita
		do
			local w = new()
			w.less = true
			w.people = { { UserId = 1, at = frame * Vector3.new(0, 3, 6), velocity = frame:VectorToWorldSpace(Vector3.new(0, 0, -16)) } }
			wait(w, 0.1)
			t.check(math.abs(w.read().Left) > 60 and not w.read().Moving, label .. ": menos movimento: aberto direto")
			w.gate:SetAttribute("Open", true)
			w.step(1 / FPS)
			t.check(w.read().Broken and w.read().Fall == 1, label .. ": arrombado direto")
			w.gate:SetAttribute("Open", false)
			w.people = {}
			wait(w, 0.2)
			t.check(w.atRest(1e-3), label .. ": e fechado direto")
			t.eq(#w.sounds, 0, label .. ": menos movimento, sem barulho")

			w = new()
			w.space.CurrentCamera.CFrame = frame * CFrame.new(0, 10, r.Far + 20)
			wait(w, 0.1)
			w.gate:SetAttribute("Open", true)
			w.step(1 / FPS)
			t.check(w.read().Broken and w.read().Fall == 1 and #w.sounds == 0, label .. ": longe, direto e calado")
			-- a base refeita arrombada e com o dono perto: já nasce no estado de agora
			w = new()
			w.build()
			w.gate.Attributes.Open = true
			w.scan()
			w.step(1 / FPS)
			t.check(w.read().Broken and w.read().Fall == 1 and w.read().Away and #w.sounds == 0, label .. ": base refeita arrombada nasce arrombada")
			w.people = { { UserId = 1, at = frame * Vector3.new(0, 3, -4) } }
			w.build()
			w.scan()
			w.step(1 / FPS)
			t.check(w.read().Open and #w.sounds == 0, label .. ": refeita com o dono no portão nasce aberta")
			w.people = {}
			wait(w, 2)
			t.check(w.atRest(1e-3), label .. ": e fecha")
			t.eq(#w.warns, 0, label .. ": " .. tostring(w.warns[1]))
		end
	end
end
