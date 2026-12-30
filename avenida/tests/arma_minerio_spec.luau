--[[
	A arma de cada degrau (WeaponBuilder.Weapon(id, visual, degrau)): sem o modelo do degrau, a de sempre com as cores do minério, sem perder o que a faz ser ela (a fita
	do taco, o elástico); com o modelo, ele, no tamanho e no lugar da ficha (ArmShapes). O visual raro manda em tudo. As três novas e a luva têm a versão de código.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")

return function(t)
	luau.load(t.readFile("avenida/tools/preview/plotshim.luau"), { debugName = "plotshim" })() -- empresta o Model:ScaleTo
	local Color3, Vector3 = roblox.Color3, roblox.Vector3
	local Book, View, Config = t.require("ReplicatedStorage/Shared/LevelBook"), t.require("ReplicatedStorage/Shared/ShopView"), t.require("ReplicatedStorage/Shared/Config")
	local shapes: { [string]: { number } } = {}
	local stores: any = {}
	local env: any = {
		script = { Parent = { LevelBook = Book, ArmShapes = shapes } }, require = function(m) return m end,
		game = { GetService = function(_, place) return { FindFirstChild = function(_, name) return if name == "Models3D" then stores[place] else nil end } end },
	}
	for _, class in { "Instance", "Vector3", "CFrame", "Color3", "Enum" } do
		env[class] = (roblox :: any)[class]
	end
	env.script.Parent.ModelStore = luau.load(t.readFile("avenida/src/ReplicatedStorage/Shared/ModelStore.luau"), { debugName = "ModelStore", environment = env })()
	local W = luau.load(t.readFile("avenida/src/ReplicatedStorage/Shared/WeaponBuilder.luau"), { debugName = "WeaponBuilder", environment = env })()

	local function colors(model): { [string]: number }
		local out = {}
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") and d.Transparency < 1 then
				local key = string.upper(d.Color:ToHex())
				out[key] = (out[key] or 0) + 1
			end
		end
		return out
	end
	local function tone(star, n)
		local c = Book.Ores[star].Tone[n]
		return string.upper(Color3.fromRGB(c[1], c[2], c[3]):ToHex())
	end
	local ids = View.Weapons()
	for _, id in ids do
		local seen = {}
		for star = 1, 8 do
			local model, handle, muzzle = W.Weapon(id, nil, star)
			local got = colors(model)
			t.check(got[tone(star, 1)] ~= nil, id .. " " .. star .. ": tem a cor do corpo do minério")
			t.check(got[tone(star, 2)] ~= nil or got[tone(star, 3)] ~= nil, id .. " " .. star .. ": e mais um tom dele")
			t.check(handle.Name == "Handle" and muzzle.Parent == handle and model.PrimaryPart == handle, id .. ": a pega e o cano")
			local key = ""
			for c in got do
				key ..= c
			end
			t.check(not seen[key], id .. ": cada degrau é de uma cor")
			seen[key] = true
			for _, d in model:GetDescendants() do
				if d:IsA("BasePart") then
					t.check(not d.CanCollide and not d.CanQuery and not d.Anchored and d.Massless, id .. ": " .. d.Name .. " não atrapalha o corpo")
				end
			end
			model:Destroy()
		end
	end
	-- o que faz ela ser ela continua
	t.check(colors((W.Weapon("Estilingue", nil, 5)))["FF6FB5"] ~= nil, "o elástico do estilingue continua cor-de-rosa")
	t.check(colors((W.Weapon("TacoAluminio", nil, 7)))["FFCE36"] ~= nil, "as listras do taco de alumínio também")
	-- sem degrau, e com visual raro, como sempre foi
	local plain, rare = colors((W.Weapon("TacoMadeira"))), colors((W.Weapon("TacoMadeira", "RaraPicole", 8)))
	t.check(plain["C48C4E"] ~= nil, "sem degrau, a arma de sempre")
	t.check(rare["FF4F7E"] ~= nil and rare[tone(8, 1)] == nil, "o visual raro manda na cara da arma")

	-- com o modelo do degrau: ele, do tamanho e no lugar da ficha, venha de onde vier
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
	for place, star in { ReplicatedStorage = 4, ServerStorage = 5 } do
		local list = roblox.Instance.new("Folder")
		local template, piece = roblox.Instance.new("Model"), roblox.Instance.new("Part")
		piece.Name, piece.Size, piece.CFrame, piece.Parent = "Corpo_FFFFFF", Vector3.new(0.5, 2, 0.5), roblox.CFrame.new(9, 9, 9), template
		template.Name, template.WorldPivot, template.Parent = "ArmaTacoMadeira" .. star, piece.CFrame, list
		stores[place] = list
		shapes["ArmaTacoMadeira" .. star] = { 4, 0.1, 1.25, 0 }
		local model = W.Weapon("TacoMadeira", nil, star)
		local body = model:FindFirstChild("Model3D")
		t.check(body ~= nil and body:FindFirstChild("Corpo_FFFFFF") ~= nil, place .. ": o modelo do degrau")
		if body then
			t.check(math.abs(body["Corpo_FFFFFF"].Size.Y - 4) < 1e-3, "do tamanho da ficha")
			t.check((body["Corpo_FFFFFF"].CFrame.Position - Vector3.new(0.1, 1.25, 0)).Magnitude < 1e-3, "e no lugar dela")
		end
		t.eq(#body:GetChildren(), 1, "sem tinta por cima")
	end
	t.eq(W.Name("Soco", 3), "ArmaSoco3")
	for _, id in ids do
		t.check(Config.Weapons[id] ~= nil and #id > 0, id)
	end
end
