--[[
	Os visuais raros das armas no WeaponBuilder: Weapon(id, look). Só a cara muda: o Handle e o Muzzle são os da arma de sempre, com o modelo
	do Blender no lugar (Models3D) ou, sem ele, a versão redonda feita por código. Sem look, tudo como antes. Usa o @lune/roblox.
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local BASE = {
	RaraPastel = "Chinelo", RaraPicole = "TacoMadeira", RaraBrasa = "Chinelo", RaraCabra = "PeDeCabra",
	RaraGalaxia = "Estilingue", RaraCuco = "TacoAluminio", RaraArara = "Pistola", RaraPorco = "TacoAluminio",
}

return function(t)
	luau.load(fs.readFile("avenida/tools/preview/plotshim.luau"), { debugName = "plotshim" })() -- empresta o Model:ScaleTo, que o Lune não tem
	local models = nil :: any
	local env: any = { script = { Parent = {} }, require = function(m) return m end, game = { GetService = function()
		return { FindFirstChild = function(_, name)
			return if name == "Models3D" then models else nil
		end }
	end } }
	for _, class in { "Instance", "Vector3", "CFrame", "Color3", "Enum" } do
		(env :: any)[class] = (roblox :: any)[class]
	end
	env.script.Parent.ModelStore = luau.load(t.readFile("avenida/src/ReplicatedStorage/Shared/ModelStore.luau"), { debugName = "ModelStore", environment = env })()
	local W = luau.load(t.readFile("avenida/src/ReplicatedStorage/Shared/WeaponBuilder.luau"), { debugName = "WeaponBuilder", environment = env })()
	local rows = {}
	for _, row in serde.decode("json", t.readFile("avenida/art/blender/out/models.json")) do
		rows[row.name] = row
	end

	local function text(cf)
		local out = {}
		for _, v in { cf:GetComponents() } do
			table.insert(out, ("%.4f"):format(v))
		end
		return table.concat(out, " ")
	end
	local function describe(model)
		local out = {}
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") then
				table.insert(out, table.concat({ d.Name, tostring(d.Size), text(d.CFrame), tostring(d.Color), tostring(d.Material), tostring(d.Transparency), tostring(d.Shape) }, "|"))
			elseif not d:IsA("WeldConstraint") then
				table.insert(out, d.ClassName .. " " .. d.Name)
			end
		end
		return table.concat(out, "\n")
	end
	local function seen(model)
		local out = {}
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") and d.Transparency < 1 then
				table.insert(out, d)
			end
		end
		return out
	end
	-- o que sai voando quando a arma é jogada (o chinelo): o WeaponFX copia o primeiro Model3D da ferramenta ou, sem ele, só o Handle
	local function thrown(model)
		local from = model:FindFirstChild("Model3D") or model:FindFirstChild("Handle")
		return if from:IsA("BasePart") then (if from.Transparency < 1 then 1 else 0) else #seen(from)
	end
	local function corners(p)
		local out, half = {}, p.Size / 2
		for _, x in { -1, 1 } do
			for _, y in { -1, 1 } do
				for _, z in { -1, 1 } do
					table.insert(out, (p.CFrame * roblox.CFrame.new(half.X * x, half.Y * y, half.Z * z)).Position)
				end
			end
		end
		return out
	end

	-- sem look, com um look que não existe ou com o de outra arma: a arma de sempre, peça por peça
	for _, id in { "Chinelo", "TacoMadeira", "PeDeCabra", "Estilingue", "TacoAluminio", "Pistola" } do
		local plain = describe(W.Weapon(id))
		t.eq(describe(W.Weapon(id, nil)), plain, id .. ": look nil")
		t.eq(describe(W.Weapon(id, "NaoExiste")), plain, id .. ": look que não existe")
		for look, base in BASE do
			if base ~= id then
				t.eq(describe(W.Weapon(id, look)), plain, id .. " com o visual de outra arma: " .. look)
			end
		end
	end

	for look, id in BASE do
		local plain, plainHandle, plainMuzzle = W.Weapon(id)
		local model, handle, muzzle = W.Weapon(id, look)
		local row = rows[look]
		local label = look .. " (" .. id .. ")"

		-- o Handle e o Muzzle da base, com o nome da arma (o Combat acha tudo pelo ID dela)
		t.eq(model.Name, id, label .. ": o nome do modelo é o da arma")
		t.check(model.PrimaryPart == handle and handle.Name == "Handle", label .. ": a raiz é o Handle")
		t.eq(tostring(handle.Size), tostring(plainHandle.Size), label .. ": o tamanho da pega")
		t.eq(text(handle.CFrame), text(plainHandle.CFrame), label .. ": o lugar da pega")
		t.eq(tostring(muzzle.Position), tostring(plainMuzzle.Position), label .. ": a ponta do efeito")
		t.eq(handle.Transparency, 1, label .. ": a pega da base não aparece")

		-- a versão feita por código: poucas peças, redondas, nada da arma de sempre, tudo soldado e sem encostar em ninguém
		local parts = seen(model)
		local round = 0
		t.check(#parts >= 8 and #parts <= 14, label .. ": até 14 peças, veio " .. #parts)
		local lo, hi = { math.huge, math.huge, math.huge }, { -math.huge, -math.huge, -math.huge }
		for _, p in parts do
			t.check(string.match(p.Name, "^%a+_%x%x%x%x%x%x$") or string.match(p.Name, "^%a+_%x%x%x%x%x%x_Neon$"), label .. ": o nome diz a cor: " .. p.Name)
			t.check((string.match(p.Name, "_Neon$") ~= nil) == (p.Material == roblox.Enum.Material.Neon), label .. ": o Neon do nome acende: " .. p.Name)
			t.check(p.Material ~= roblox.Enum.Material.Glass, label .. ": sem vidro")
			t.check(not p.CanCollide and not p.CanQuery and not p.CanTouch and p.Massless and not p.Anchored, label .. ": " .. p.Name .. " não atrapalha o corpo")
			local weld = p:FindFirstChildOfClass("WeldConstraint")
			t.check(weld and weld.Part0 == handle and weld.Part1 == p, label .. ": " .. p.Name .. " soldada na pega")
			if p:FindFirstChildOfClass("SpecialMesh") or p.Shape == roblox.Enum.PartType.Cylinder then
				round += 1
			end
			for _, c in corners(p) do
				for k, v in { c.X, c.Y, c.Z } do
					lo[k], hi[k] = math.min(lo[k], v), math.max(hi[k], v)
				end
			end
		end
		t.eq(thrown(model), #parts, label .. ": jogada, voa a arma inteira")
		t.check(round >= #parts - 6 and round >= 7, label .. ": quase tudo redondo, " .. round .. " de " .. #parts)
		for k = 1, 3 do -- a mesma arma: o tamanho e o lugar do modelo (os cantos da caixa de uma bola passam um pouco dela)
			t.check(math.abs(lo[k] - row.min[k]) <= 0.42 and math.abs(hi[k] - row.max[k]) <= 0.42, ("%s: a caixa no eixo %d: %.2f a %.2f, o modelo %.2f a %.2f"):format(label, k, lo[k], hi[k], row.min[k], row.max[k]))
		end
		if id == "Estilingue" then
			local found = {}
			for _, p in parts do
				for _, name in { "Band", "Pouch", "Stone" } do
					if string.match(p.Name, "^" .. name) then
						found[name] = (found[name] or 0) + 1
					end
				end
			end
			t.check(found.Band == 2 and found.Pouch == 1 and found.Stone == 1, label .. ": o elástico, a bolsa e a pedra que o WeaponFX esconde")
		end
		plain:Destroy()
		model:Destroy()
	end

	-- com o modelo enviado: ele entra do tamanho e no lugar em que foi desenhado, e as peças de código somem
	models = roblox.Instance.new("Folder")
	models.Name = "Models3D"
	for name in BASE do
		local size = roblox.Vector3.new(table.unpack(rows[name].size))
		local template = roblox.Instance.new("Model")
		template.Name = name
		local piece = roblox.Instance.new("Part")
		piece.Name = "Corpo_FFFFFF"
		piece.Size = size * 0.5 -- o Roblox entrega do tamanho que for: o WeaponBuilder acerta
		piece.CFrame = roblox.CFrame.new(3, 7, -2)
		piece.Parent = template
		template.WorldPivot = piece.CFrame
		template.Parent = models
	end
	pcall(roblox.implementMethod, "Model", "GetBoundingBox", function(model)
		local piece = model:FindFirstChildWhichIsA("BasePart", true)
		return piece.CFrame, piece.Size
	end)
	pcall(roblox.implementMethod, "Model", "PivotTo", function(model, target)
		local delta = target * model.WorldPivot:Inverse()
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") then
				d.CFrame = delta * d.CFrame
			end
		end
		model.WorldPivot = target
	end)
	for look, id in BASE do
		local model, handle, muzzle = W.Weapon(id, look)
		local _, plainHandle, plainMuzzle = W.Weapon(id)
		local parts = seen(model)
		t.eq(#parts, 1, look .. ": só o modelo aparece")
		t.eq(thrown(model), 1, look .. ": jogada, voa o modelo do Blender")
		local p, row = parts[1], rows[look]
		t.check(p and p.Parent.Name == "Model3D", look .. ": o modelo do Blender no lugar das peças")
		if p then
			for k, axis in { "X", "Y", "Z" } do
				t.check(math.abs(p.Size[axis] - row.size[k]) < 2e-3, look .. ": o tamanho no eixo " .. axis)
				t.check(math.abs(p.CFrame.Position[axis] - row.center[k]) < 2e-3, look .. ": o lugar no eixo " .. axis)
			end
		end
		t.eq(tostring(muzzle.Position), tostring(plainMuzzle.Position), look .. ": a ponta do efeito, com o modelo")
		t.eq(text(handle.CFrame), text(plainHandle.CFrame), look .. ": a pega, com o modelo")
	end
end
