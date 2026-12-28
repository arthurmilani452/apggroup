--[[
	A esteira não faz barulho (pedido do dono, 27/12/2026: "tira o barulho da esteira"). Com a lona ligada, em qualquer nível, para quem corre e para quem
	passa perto, não existe som contínuo: nem criado, nem mudo tocando. Os passos do Roblox de quem corre nela ficam mudos e voltam quando ele desce. Sobram
	só os toques curtos e baixos que respondem a algo (o nível novo, o acerto do mini-jogo, a contagem). O motor continua sendo o da furadeira do Banco.
	  1) o SoundFX de verdade, com três esteiras ligadas em volta da câmera: ninguém pede laço nem cria som;
	  2) os passos: os da pessoa e os do vizinho, e os de quem chega na lona em cima de um veículo da corrida (o RideFX também os cala);
	  3) o texto de todos os scripts: quem voltar a ligar um som contínuo na esteira cai aqui.
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local Vector3 = require("@lune/roblox").Vector3

local CLIENT = "avenida/src/StarterPlayer/StarterPlayerScripts/"
local LOUD = 0.5 -- o toque mais alto da esteira: metade do volume de um efeito

-- as Instances de mentira: só nome, classe, filhos, atributos e o Volume dos sons
local function thing(name: string, class: string, marks: { [string]: any }?, kids: { any }?): any
	local self: any = { Name = name, Class = class, Marks = marks or {}, Kids = {}, Heard = {} }
	function self:IsA(kind: string): boolean
		return kind == class or (kind == "BasePart" and class == "Part")
	end
	function self:FindFirstChild(key: string): any
		for _, kid in self.Kids do
			if kid.Name == key then
				return kid
			end
		end
		return nil
	end
	self.WaitForChild = self.FindFirstChild
	function self:GetChildren(): { any }
		return table.clone(self.Kids)
	end
	function self:GetAttribute(key: string): any
		return self.Marks[key]
	end
	function self:SetAttribute(key: string, value: any)
		self.Marks[key] = value
		for _, fn in self.Heard[key] or {} do
			fn()
		end
	end
	function self:GetAttributeChangedSignal(key: string): any
		return { Connect = function(_, fn)
			self.Heard[key] = self.Heard[key] or {}
			table.insert(self.Heard[key], fn)
			return { Disconnect = function() end }
		end }
	end
	for _, kid in kids or {} do
		kid.Parent = self
		table.insert(self.Kids, kid)
	end
	return self
end

return function(t)
	local Config = t.require("ReplicatedStorage/Shared/Config")

	-- 1) três esteiras ligadas em volta da câmera ---------------------------------------------------------------------------------------------
	local loops, made, sounds = {}, {}, {}
	local steps: { any } = {}
	local people = {}
	local plots = {}
	for n = 1, 3 do
		local sound = thing("Running", if n == 3 then "AudioPlayer" else "Sound")
		sound.Volume = 0.65
		steps[n] = sound
		people[n] = thing("Pessoa" .. n, "Player", { Treading = if n == 1 then true else nil }) -- a 1 é a pessoa desta tela
		people[n].UserId = 100 + n
		people[n].Character = thing("Boneco", "Model", nil, { thing("HumanoidRootPart", "Part", nil, { sound }) })
		local belt = thing("Belt", "Part")
		belt.Position = Vector3.new(n * 5, 0, 0)
		belt.AssemblyLinearVelocity = Vector3.new(-120, 0, 0)
		plots[n] = thing("Plot" .. n, "Model", { Owner = 100 + n }, { thing("Built", "Folder", nil, { thing("Treadmill", "Model", { Running = true, Level = 80, Tier = 5 }, { belt }) }) })
	end
	local world = thing("Workspace", "Workspace", nil, { thing("Plots", "Folder", nil, plots), thing("Shops", "Folder"), thing("SmallShops", "Folder") })
	world.CurrentCamera = { CFrame = { Position = Vector3.new(0, 4, 0) } }
	local shared = thing("Shared", "Folder", nil, { thing("Config", "ModuleScript"), thing("SoundRules", "ModuleScript") })
	local services: { [string]: any } = {
		ReplicatedStorage = thing("ReplicatedStorage", "ReplicatedStorage", nil, { shared }),
		Players = { LocalPlayer = people[1], GetPlayerByUserId = function(_, id) return people[id - 100] end, GetPlayers = function() return people end },
	}
	local threads = {}
	local modules: { [string]: any } = {
		Config = Config, SoundRules = t.require("ReplicatedStorage/Shared/SoundRules"),
		FX = {
			Loop = function(name) table.insert(loops, name) return { Destroy = function() end } end,
			Sound = function(name) table.insert(sounds, name) end,
		},
	}
	local env = setmetatable({
		game = { GetService = function(_, name) return services[name] end },
		workspace = world, script = { Parent = thing("Scripts", "Folder", nil, { thing("FX", "ModuleScript") }) },
		require = function(at) return modules[at.Name] end,
		Instance = { new = function(class) table.insert(made, class) return thing(class, class) end },
		task = {
			spawn = function(fn) local co = coroutine.create(fn) table.insert(threads, co) assert(coroutine.resume(co)) return co end,
			wait = function() coroutine.yield() return 0.5 end, delay = function() end,
		},
		warn = function(...) error(table.concat({ ... }, " ")) end,
	}, { __index = getfenv() })
	local SoundFX = luau.load(t.readFile(CLIENT .. "SoundFX.luau"), { debugName = "SoundFX", environment = env :: any })()
	SoundFX.Start()
	local function pass(times: number)
		for _ = 1, times do
			for _, co in threads do
				if coroutine.status(co) == "suspended" then
					assert(coroutine.resume(co))
				end
			end
		end
	end
	pass(20)
	t.eq(#loops, 0, "nenhum laço com a lona ligada: " .. table.concat(loops, ","))
	t.eq(#made, 0, "nenhum som criado: " .. table.concat(made, ","))
	t.eq(#sounds, 0, "nem um toque atrás do outro: " .. table.concat(sounds, ","))

	-- 2) os passos ----------------------------------------------------------------------------------------------------------------------------
	for n = 1, 3 do
		t.eq(steps[n].Volume, 0, "os passos de quem corre na esteira ficam mudos (" .. n .. ")")
	end
	local function belt(n: number): any
		return plots[n]:FindFirstChild("Built"):FindFirstChild("Treadmill")
	end
	belt(2):SetAttribute("Running", false)
	pass(1)
	t.eq(steps[2].Volume, 0.65, "o vizinho desceu: os passos dele voltam como eram")
	t.eq(steps[1].Volume, 0, "e os de quem continua, não")
	-- os da própria pessoa são na hora: a tela dela sabe antes do servidor (o atributo Treading), que ainda diz que a lona anda
	people[1]:SetAttribute("Treading", nil)
	t.eq(steps[1].Volume, 0.65, "a própria pessoa desceu: os passos voltam na hora")
	pass(2)
	t.eq(steps[1].Volume, 0.65, "e ficam")
	people[1]:SetAttribute("Treading", true)
	t.eq(steps[1].Volume, 0, "a lona pegou de novo: mudos na hora")
	people[1]:SetAttribute("Treading", nil)
	-- chegou de bicicleta na própria esteira: os dois calam os mesmos passos, e o servidor só tira o veículo depois de ver a corrida
	SoundFX.Hush(steps[1], "veiculo", true)
	t.eq(steps[1].Volume, 0, "em cima da bicicleta")
	people[1]:SetAttribute("Treading", true)
	SoundFX.Hush(steps[1], "veiculo", false)
	t.eq(steps[1].Volume, 0, "a bicicleta sumiu e ele corre na lona: continua mudo")
	pass(3)
	t.eq(steps[1].Volume, 0, "e não volta no meio da corrida")
	people[1]:SetAttribute("Treading", nil)
	t.eq(steps[1].Volume, 0.65, "desceu da esteira: os passos voltam inteiros")
	-- a ordem contrária: subiu no veículo com a lona ainda ligada
	people[1]:SetAttribute("Treading", true)
	SoundFX.Hush(steps[1], "veiculo", true)
	people[1]:SetAttribute("Treading", nil)
	t.eq(steps[1].Volume, 0, "a lona parou, mas ele está em cima do veículo")
	pass(3)
	t.eq(steps[1].Volume, 0, "a conferência da esteira não mexe no silêncio do veículo")
	SoundFX.Hush(steps[1], "veiculo", true) -- pedir duas vezes o mesmo não guarda o mudo como se fosse o volume dele
	SoundFX.Hush(steps[1], "veiculo", false)
	t.eq(steps[1].Volume, 0.65, "desceu: voltam")
	SoundFX.Hush(steps[1], "veiculo", false)
	t.eq(steps[1].Volume, 0.65, "soltar de novo não faz nada")
	-- o vizinho que chega de veículo na esteira dele, e o que some no meio
	SoundFX.Hush(steps[2], "veiculo", true)
	belt(2):SetAttribute("Running", true)
	pass(1)
	SoundFX.Hush(steps[2], "veiculo", false)
	t.eq(steps[2].Volume, 0, "o vizinho na lona: mudo aqui também")
	belt(2):SetAttribute("Running", false)
	pass(1)
	t.eq(steps[2].Volume, 0.65, "e volta")
	-- ninguém mais mexe no volume dos passos: quem quer calar pede ao SoundFX, com o motivo
	for _, entry in fs.readDir(CLIENT) do
		local text = if string.sub(entry, -5) == ".luau" and entry ~= "SoundFX.luau" then fs.readFile(CLIENT .. entry) else ""
		if string.find(text, ':FindFirstChild("Running")', 1, true) then
			for name in string.gmatch(text, '(%w+) = [^\n]-:FindFirstChild%("Running"%)') do
				t.eq(string.find(text, "%f[%w]" .. name .. "%.Volume"), nil, entry .. " mexe sozinho no volume dos passos")
			end
			t.eq(string.find(text, "%f[%w]steps%.Volume"), nil, entry .. " guarda ou devolve o volume dos passos")
		end
	end
	t.check(string.find(t.readFile(CLIENT .. "RideFX.luau"), 'SoundFX.Hush(sound, "veiculo", true)', 1, true) ~= nil, "o RideFX pede")
	t.check(string.find(t.readFile(CLIENT .. "RideFX.luau"), 'SoundFX.Hush(steps, "veiculo", false)', 1, true) ~= nil, "e devolve")
	-- renasceu em cima dela: o boneco novo também fica mudo, e o som que sumiu não prende ninguém
	local new = thing("Running", "Sound")
	new.Volume = 0.65
	steps[3].Parent = nil
	people[3].Character = thing("Boneco", "Model", nil, { thing("HumanoidRootPart", "Part", nil, { new }) })
	pass(2)
	t.eq(new.Volume, 0, "o boneco novo")
	people[3].Character = nil -- sem boneco: nada para calar, nada quebra
	pass(2)
	people[3].Character = thing("Boneco", "Model")
	pass(2)

	-- 3) o texto: a esteira não liga som contínuo em lugar nenhum -------------------------------------------------------------------------------
	local seen = 0
	local function scan(folder: string)
		for _, entry in fs.readDir(folder) do
			if string.sub(entry, 1, 9) == "Treadmill" and string.sub(entry, -5) == ".luau" then
				seen += 1
				local text = fs.readFile(folder .. entry)
				for _, bad in { "FX.Loop(", 'Instance.new("Sound")', '"AudioPlayer"', 'UI.create("Sound"', "SoundId", "LoopVolume" } do
					t.eq(string.find(text, bad, 1, true), nil, entry .. ": " .. bad)
				end
			end
		end
	end
	scan(CLIENT)
	scan("avenida/src/ServerScriptService/Game/")
	scan("avenida/src/ReplicatedStorage/Shared/")
	t.check(seen >= 8, "leu os módulos da esteira (" .. seen .. ")")
	local drill = 0
	for _, entry in fs.readDir(CLIENT) do
		if string.sub(entry, -5) == ".luau" then
			local text = fs.readFile(CLIENT .. entry)
			for _ in string.gmatch(text, 'FX%.%a+%("Treadmill"') do
				t.eq(entry, "CofraoWorld.luau", "o motor só toca na furadeira do Banco")
				drill += 1
			end
			t.eq(string.find(text, "Sounds.Treadmill", 1, true), nil, entry .. ": o motor pelo ID")
		end
	end
	t.eq(drill, 1, "a furadeira do Banco continua com o motor dela")
	t.check(string.find(t.readFile(CLIENT .. "CofraoWorld.luau"), 'FX.Loop("CofraoFura", d.Nose) or FX.Loop("Treadmill", d.Nose)', 1, true) ~= nil, "na mesma linha")
	local AssetIds = t.require("ReplicatedStorage/Shared/AssetIds")
	t.check(string.find(AssetIds.som_fx_esteira, "^rbxassetid://%d+$") ~= nil and Config.Sounds.Treadmill == AssetIds.som_fx_esteira, "e o arquivo dela também")
	t.eq(string.find(t.readFile("avenida/src/ReplicatedStorage/Shared/SoundRules.luau"), "Belt", 1, true), nil, "SoundRules: a regra do laço saiu")
	-- os toques curtos: todos baixos
	local short = 0
	for volume in string.gmatch(t.readFile(CLIENT .. "TreadmillGames.luau"), "sound%(show, [^\n]-, (%d[%d%.]*)[,%)]") do
		short += 1
		t.check((tonumber(volume) :: number) <= LOUD, "um toque do mini-jogo alto demais: " .. volume)
	end
	t.check(short >= 5, "a varredura achou os toques do mini-jogo (" .. short .. ")") -- quantos são é do mini-jogo; aqui só importa que sejam baixos
	local level = string.match(t.readFile(CLIENT .. "TreadmillRun.luau"), 'FX%.Sound%(if stage then "Legendary" else "LevelUp", nil, ([%d%.]+)%)')
	t.check(level ~= nil and (tonumber(level) :: number) <= LOUD, "o nível novo toca baixo: " .. tostring(level))
end
