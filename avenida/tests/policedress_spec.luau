--[[
	A tropa nova (Config.TroopLook): os mesmos cinco policiais redesenhados, com três patentes.
	- a ficha: quem é quem não muda (Id, tipo, nome, tamanho, arma e som: os clipes são os mesmos do PoliceLook);
	- as contas do PoliceDress: a patente de cada zona, o que aparece em cada uma, as cores e o que acende;
	- o corpo montado pelo GuardBody, pelo CraftedBody e pelo PoliceBody DE VERDADE com os rótulos do models.json, nas três patentes; sem os modelos, o de hoje;
	- as luzes (CopLights de verdade): acendem quando ele vê o ladrão, a sirene alterna, e tudo volta à cor de antes; com "menos movimento" ou "gráficos leves" não pisca.
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local CFrame, Color3, Enum, Instance, Vector3 = roblox.CFrame, roblox.Color3, roblox.Enum, roblox.Instance, roblox.Vector3
local SHARED, GAME, SCREEN = "ReplicatedStorage/Shared/", "avenida/src/ServerScriptService/Game/", "avenida/src/StarterPlayer/StarterPlayerScripts/"
local NEON, PLAIN = Enum.Material.Neon, Enum.Material.SmoothPlastic

return function(t)
	local Config, Dress = t.require(SHARED .. "Config"), t.require(SHARED .. "PoliceDress")
	local LOOK, OLD = Config.TroopLook, Config.PoliceLook
	local RANKS = { "Rua", "Tropa", "Elite" }

	local function same(a: any, b: any): boolean
		if type(a) ~= "table" or type(b) ~= "table" then
			return a == b
		end
		for k, v in a do
			if not same(v, b[k]) then
				return false
			end
		end
		for k in b do
			if a[k] == nil then
				return false
			end
		end
		return true
	end

	---------------------------------------------------------------- a ficha
	t.eq(#LOOK.People, #OLD.People, "os mesmos cinco")
	for _, old in OLD.People do
		local new, k = Dress.Person(Config, old.Id)
		t.check(new ~= nil and LOOK.People[k] == new, old.Id .. " está na tropa nova")
		for _, key in { "Id", "Kind", "Name", "Scale", "Head", "Tool", "Swing", "Eyes" } do
			t.check(same(new[key], old[key]), `{old.Id}: {key} é o de hoje (os clipes e a briga são os mesmos)`)
		end
		t.eq(new.Model, "Pol2" .. old.Id)
		t.check(Config.Models[new.Model] ~= nil, new.Model .. " tem linha no Config.Models")
		-- a cara de grito (Pedestrians.Face) lê person.Wear.Mouth: sem a tabela, o rosto dava erro na hora em que ele via o ladrão
		t.check(type(new.Wear) == "table" and type(new.Wear.Mouth) == "table", old.Id .. " tem Wear.Mouth")
	end
	t.check(Config.Models[LOOK.Body] ~= nil)
	t.eq(Dress.Person(Config, "Ninguem"), nil)

	---------------------------------------------------------------- as contas
	local want = { "Rua", "Rua", "Rua", "Tropa", "Elite", "Elite" }
	for zone, rank in want do
		t.eq(Dress.Rank(Config, zone), rank, "a patente da zona " .. zone)
	end
	t.eq(Dress.Rank(Config, 0), "Rua")
	t.eq(Dress.Rank(Config, 40), "Elite")
	t.eq(Dress.Rank(Config, nil), "Rua")
	local function where(label: string): string
		local out = {}
		for _, rank in RANKS do
			if Dress.Shown(LOOK, label, rank) then
				table.insert(out, rank)
			end
		end
		return table.concat(out, "+")
	end
	t.eq(where("HeadOlho"), "Rua+Tropa+Elite")
	t.eq(where("HeadQuepeGala"), "Rua+Elite")
	t.eq(where("TorsoDragonaFarda"), "Rua+Tropa")
	t.eq(where("TorsoCapaRua"), "Rua")
	t.eq(where("HeadCapaceteTropa"), "Tropa")
	t.eq(where("TorsoCapaElite"), "Elite")
	local fake = { Id = "X", Colors = { Skin = { 1, 2, 3 }, Shirt = { 4, 5, 6 } }, Dress = { Elite = { Body = { Skin = { 9, 9, 9 } }, Gear = { HandRBola = { 7, 7, 7 } } } } }
	local worn = Dress.Wearing(LOOK, fake, "Elite", { "HeadOlho", "TorsoCapaRua", "TorsoCapaElite" })
	t.check(same(worn.Skip, { "TorsoCapaRua" }), "só fica de fora o que é de outra patente")
	t.check(same(worn.Colors.Skin, { 9, 9, 9 }) and same(worn.Colors.Shirt, LOOK.Dress.Elite.Body.Shirt), "a cor da pessoa ganha da de todos")
	t.check(same(fake.Colors.Shirt, { 4, 5, 6 }) and fake.Skip == nil, "a ficha de verdade não muda")
	t.check(same(Dress.Wearing(LOOK, fake, "Rua", {}).Colors, fake.Colors), "na rua, as cores são as dela")
	t.check(same(Dress.Paint(LOOK, fake, "Elite", "HandRBola", "ffc42e"), { 7, 7, 7 }))
	t.check(same(Dress.Paint(LOOK, fake, "Elite", "HeadQuepeGala", "2c74ff"), LOOK.Dress.Elite.Gear.HeadQuepeGala), "o rótulo ganha da cor")
	t.check(same(Dress.Paint(LOOK, fake, "Tropa", "TorsoQualquer", "ffc42e"), LOOK.Dress.Tropa.Gear.FFC42E), "sem o rótulo, vale a cor (o hex vem minúsculo do Roblox)")
	t.eq(Dress.Paint(LOOK, fake, "Rua", "HeadQuepeGala", "2c74ff"), nil)
	-- o que acende
	for label, lamp in { HeadOlho = "Eye", HeadIris = "Iris", HeadViseiraTropa = "Glass", TorsoLuzTropa = "Glass", TorsoSirene = "Red", HeadGiroGala = "Blue" } do
		t.eq(Dress.Lamp(label), lamp, label)
	end
	for _, label in { "HeadPupila", "TorsoPeito", "HeadPisca", "HandRDedos" } do
		t.eq(Dress.Lamp(label), nil, label .. " não acende")
	end
	for _, rank in RANKS do
		t.eq(Dress.Glow(LOOK, rank, "Eye", false, 0), nil, "sem ladrão, apagado")
		t.check(Dress.Glow(LOOK, rank, "Red", true, 0) ~= nil and Dress.Glow(LOOK, rank, "Blue", true, 0) == nil, "a vermelha, depois a azul")
		t.check(Dress.Glow(LOOK, rank, "Red", true, 1) == nil and Dress.Glow(LOOK, rank, "Blue", true, 1) ~= nil)
		t.check(Dress.Glow(LOOK, rank, "Red", true, nil) ~= nil and Dress.Glow(LOOK, rank, "Blue", true, nil) ~= nil, "sem piscar, as duas acesas")
		t.check(Dress.Glow(LOOK, rank, "Eye", true, 0) ~= nil and Dress.Glow(LOOK, rank, "Eye", true, 1) ~= nil, "o olho não pisca com a sirene")
	end
	t.check(not same(Dress.Glow(LOOK, "Elite", "Eye", true, 0), Dress.Glow(LOOK, "Rua", "Eye", true, 0)), "o olho da elite é de ouro")
	t.check(1 / (2 * LOOK.Glow.Flash) < 3, "menos de três piscadas por segundo")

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
	for _, look in { OLD, LOOK } do
		stock(look.Body)
		for _, person in look.People do
			stock(person.Model)
		end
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
		return file("GuardBody")
	end
	local ids: { [string]: any } = {}
	for name in rows do
		if string.match(name, "^Pol") then
			ids[name], Config.Models[name] = Config.Models[name], 0
		end
	end
	store.Parent = server
	local GuardBody = load()
	for _, person in LOOK.People do
		local all = {}
		for name in rows[person.Model].part_centers do
			local label = string.match(name, "^(.-)_%x%x%x%x%x%x")
			if label then
				all[label] = (all[label] or 0) + 1
			end
		end
		for _, rank in RANKS do
			local who = person.Id .. " (" .. rank .. ")"
			local body = GuardBody.Build("Officer", person.Id, 1, nil, rank)
			t.eq(body:GetAttribute("Body"), person.Id, who)
			t.eq(body:GetAttribute("Dress"), rank, who .. ": a tela sabe a patente")
			t.eq(LOOK.People[body:GetAttribute("Outfit")], person, who .. ": o número é o da ficha nova")
			local seen, lit, visible = {}, {}, 0
			for _, p in body.Wear:GetChildren() do
				seen[p.Name] = (seen[p.Name] or 0) + 1
				lit[Dress.Lamp(p.Name) or ""] = true
				visible += if p.Transparency < 1 then 1 else 0
				local paint = Dress.Paint(LOOK, person, rank, p.Name, string.upper(p.Color:ToHex()))
				t.check(paint == nil or Color3.fromRGB(paint[1], paint[2], paint[3]):ToHex() == p.Color:ToHex(), who .. ": já pintada: " .. p.Name)
			end
			for label, count in all do
				t.eq(seen[label] or 0, if Dress.Shown(LOOK, label, rank) then count else 0, who .. ": " .. label)
			end
			t.check(visible <= 26, `{who}: {visible} peças à vista (o teto é 26)`)
			t.check(lit.Eye and lit.Iris and lit.Red and lit.Blue, who .. ": tem olho e sirene para acender")
			t.eq(lit.Glass == true, rank == "Tropa", who .. ": só a tropa tem viseira")
			for _, label in { person.Wink[1], person.Wink[2], person.Angry[1], person.Calm[1], person.Scream, "HandRDedos" } do
				t.eq(seen[label], 1, `{who}: tem {label}`)
			end
			local hat = 0
			for _, label in person.Hat do
				hat += seen[label] or 0
			end
			t.eq(hat > 0, rank ~= "Tropa" or person.Id == "Lurdinha", who .. ": o quepe voa no susto; o capacete fica preso (o coque dela voa sempre)")
		end
	end
	-- sem a patente (os seguranças), desligado ou sem o modelo novo: o de hoje
	t.eq(GuardBody.Build("Officer", "Bigode", 1):GetAttribute("Dress"), nil)
	LOOK.On = false
	t.eq(GuardBody.Build("Officer", "Bigode", 1, nil, "Rua"):GetAttribute("Dress"), nil, "desligado")
	LOOK.On = true
	for _, name in { "Pol2Bigode", LOOK.Body } do
		local gone = store:FindFirstChild(name)
		gone.Parent = nil
		local body = GuardBody.Build("Officer", "Bigode", 1, nil, "Rua")
		t.check(body:GetAttribute("Dress") == nil and body:GetAttribute("Body") == "Bigode", `sem o {name}, o Vassoura de hoje`)
		gone.Parent = store
	end
	for _, line in warnings do
		t.check(string.find(line, "não montou (fica o de sempre)", 1, true) == nil, line)
	end
	for name, id in ids do
		Config.Models[name] = id
	end

	---------------------------------------------------------------- as luzes
	local me = Instance.new("Folder")
	local env: any = setmetatable({
		script = { Parent = {} },
		game = { GetService = function(_, name)
			return if name == "Players" then { LocalPlayer = me } else { WaitForChild = function() return { WaitForChild = function(_, k) return k end } end }
		end },
		require = function(name) return t.require(SHARED .. name) end, Color3 = Color3, Enum = Enum,
	}, { __index = _G })
	local Lights = luau.load(fs.readFile(SCREEN .. "CopLights.luau"), { debugName = "CopLights", environment = env })()
	local cop = GuardBody.Build("Officer", "Coxinha", 1, nil, "Tropa")
	local before: { [any]: any } = {}
	for _, p in cop.Wear:GetChildren() do
		before[p] = { p.Color:ToHex(), p.Material }
	end
	t.eq(Lights.Of(GuardBody.Build("Officer", "Coxinha", 1)), nil, "o boneco de hoje não acende")
	local on = Lights.Of(cop)
	local wear = cop.Wear
	Lights.Set(on, true, 0)
	t.check(wear.HeadOlho.Material == NEON and wear.HeadIris.Material == NEON and wear.HeadPupila.Material ~= NEON, "o olho acende e a pupila continua escura")
	t.check(wear.HeadViseiraTropa.Material == NEON, "e a viseira")
	t.check(wear.TorsoSirene.Material == NEON and wear.TorsoGiro.Material == PLAIN, "a vermelha primeiro")
	Lights.Set(on, true, 1)
	t.check(wear.TorsoSirene.Material == PLAIN and wear.TorsoGiro.Material == NEON and wear.HeadOlho.Material == NEON, "depois a azul, e o olho segue aceso")
	Lights.Set(on, true, nil)
	t.check(wear.TorsoSirene.Material == NEON and wear.TorsoGiro.Material == NEON, "sem piscar, as duas")
	Lights.Set(on, false, 0)
	for p, was in before do
		t.check(p.Color:ToHex() == was[1] and p.Material == was[2], p.Name .. " volta ao que era")
	end
	t.check(Lights.Beat(0) == 0 and Lights.Beat(LOOK.Glow.Flash * 1.5) == 1 and Lights.Beat(LOOK.Glow.Flash * 2.5) == 0, "a batida alterna")
	for _, mark in { "LessMotion", "LowGfx" } do
		me:SetAttribute(mark, true)
		t.eq(Lights.Beat(0), nil, mark .. ": não pisca")
		me:SetAttribute(mark, nil)
	end
end
