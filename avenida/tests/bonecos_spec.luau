--[[
	Os policiais e os seguranças feitos no Blender (Shared/Crew, Game/CraftedBody e o GuardBody DE VERDADE, no Lune). Os modelos são de mentira: a Pivot e um cubo
	em cada centro do models.json. Quem faz o papel deles aqui são os ladrões rivais, que têm o mesmo formato de ficha.
	- quem é quem: o Kind da ficha, revezando quem tem mais de um corpo;
	- o corpo: as 15 peças e as juntas do R15, de pé com a sola no chão, só a raiz colide, o tiro acerta o corpo e não a roupa, e o que é de outro (Skip) fica fora;
	- sem o modelo (ID 0, ou não chegou): o R15 do Roblox de sempre;
	- o jeito próprio no lugar do de todo mundo, o que o corpo faz pela velocidade, e a volta a pé depois do nocaute.
]]
local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local serde = require("@lune/serde")

local Instance, CFrame, Vector3 = roblox.Instance, roblox.CFrame, roblox.Vector3
local GAME, SHARED = "avenida/src/ServerScriptService/Game/", "ReplicatedStorage/Shared/"

return function(t)
	local Config = t.require(SHARED .. "Config")
	local Crew = t.require(SHARED .. "Crew")
	local PedRig = t.require(SHARED .. "PedRig")
	local rivals = Config.RivalLook

	-- a ficha de mentira: os três ladrões de farda
	local function person(k: number, kind: string, more: any?): any
		local row = table.clone(rivals.People[k])
		row.Kind = kind
		row.Calm, row.Angry, row.Hat = { "HeadQueixo" }, { "HeadBarra" }, { "HeadTouca", "HeadPompom" }
		for key, v in more or {} do
			row[key] = v
		end
		return row
	end
	local look = table.clone(rivals)
	look.People = {
		person(1, "Novato", { Skip = { "HeadPompom" } }), person(2, "Joalheria"), person(3, "Joalheria"), person(3, "Extra", { Id = "Outro" }),
		person(1, "Magrela", { Id = "Girafa", Skull = { Up = 1.15, Size = 1.25 } }),
	}
	local fake: any = setmetatable({ PoliceLook = look, StaffLook = false, EliteLook = false, KeeperLook = false, BeastLook = false }, { __index = Config })

	---------------------------------------------------------------- quem é quem
	local function who(kind: string, n: number): any
		local name, k = Crew.For(fake, kind, n)
		return if name then fake[name].People[k :: number].Id else nil
	end
	t.eq(who("Novato", 1), look.People[1].Id)
	t.eq(who("Joalheria", 1), look.People[2].Id)
	t.eq(who("Joalheria", 2), look.People[3].Id, "o segundo do mesmo tipo é outra pessoa")
	t.eq(who("Joalheria", 3), look.People[2].Id, "e depois começa de novo")
	t.eq(who("Extra", 1), "Outro")
	t.eq(who("Ninguem", 1), nil)
	t.eq(Crew.Find(fake, "Outro"), look.People[4])
	t.eq(select(2, Crew.Find(fake, "Outro")), "PoliceLook")
	t.eq(Crew.Find(fake, nil), nil, "quem não tem o atributo não é ninguém")

	---------------------------------------------------------------- os modelos de mentira
	local store = Instance.new("Folder")
	store.Name = "Models3D"
	local rows: { [string]: any } = {}
	for _, row in serde.decode("json", fs.readFile("avenida/art/blender/out/models.json")) do
		rows[row.name] = row
	end
	local function model(name: string): any
		local m = Instance.new("Model")
		m.Name = name
		for label, c in rows[name].part_centers do
			local p = Instance.new("Part")
			p.Name, p.Size = label, Vector3.one * 0.2
			p.CFrame = CFrame.new(40, 7, -3) * CFrame.new(c[1], c[2], c[3]) -- a Pivot não chega na origem do mundo
			p.Anchored = true
			p.Parent = m
		end
		return m
	end
	for _, name in { look.Body, look.People[1].Model, look.People[2].Model, look.People[3].Model } do
		model(name).Parent = store
	end

	---------------------------------------------------------------- o GuardBody e o CraftedBody de verdade
	local plain, waited = 0, 0 -- quantas vezes pediu o R15 do Roblox; quanto esperou por modelo
	local slow = false -- a espera cede de verdade: quem chamou segue, e a thread continua quando o teste a acordar
	local clock = 100
	local warnings = {}
	local server = Instance.new("Folder")
	local function load(): any
		local made: { [string]: any } = {}
		local env: any
		local services: any = {
			Players = { CreateHumanoidModelFromDescription = function()
				plain += 1
				error("aqui não tem")
			end },
			ReplicatedStorage = { Shared = { Config = "Config", Crew = "Crew", Strings = "Strings", PedRig = "PedRig", PoliceDress = "PoliceDress", BeastRig = "BeastRig", ModelStore = "ModelStore" }, FindFirstChild = function() return nil end },
			ServerStorage = server,
		}
		local function file(name: string): any
			made[name] = made[name] or luau.load(fs.readFile(GAME .. name .. ".luau"), { debugName = name, environment = env })()
			return made[name]
		end
		env = setmetatable({
			game = { GetService = function(_, name) return services[name] or error("serviço " .. name) end },
			script = { Parent = { CraftedBody = "CraftedBody", PoliceBody = "PoliceBody", BeastBody = "BeastBody" } },
			require = function(name)
				return if name == "Config" then fake elseif name == "CraftedBody" or name == "PoliceBody" or name == "BeastBody" then file(name)
					elseif name == "ModelStore" then luau.load(t.readFile("avenida/src/" .. SHARED .. "ModelStore.luau"), { debugName = name, environment = env })() else t.require(SHARED .. name)
			end,
			Instance = Instance, CFrame = CFrame, Vector3 = Vector3, Color3 = roblox.Color3, Enum = roblox.Enum, UDim2 = roblox.UDim2, Vector2 = roblox.Vector2,
			os = { clock = function() return clock end },
			task = { wait = function(s)
				clock += s or 0
				waited += s or 0
				if slow then
					coroutine.yield()
				end
			end, spawn = function(f) f() end },
			typeof = function(v) return if type(v) == "userdata" and pcall(function() return v.ClassName end) then "Instance" else type(v) end,
			warn = function(...) table.insert(warnings, table.concat({ ... } :: any, " ")) end,
		}, { __index = _G })
		return file("GuardBody")
	end

	-- (as peças de verdade já têm número; aqui quem diz se têm é o teste)
	local sent = {}
	for _, one in look.People do
		sent[one.Model], Config.Models[one.Model] = Config.Models[one.Model], 0
	end

	-- 1. sem os modelos: o de sempre (aqui, os blocos: o Roblox de mentira não faz R15), sem esperar por quem tem ID 0
	local GuardBody = load()
	local old = GuardBody.Build("Officer_2_1", "Novato", 1)
	t.check(old:GetAttribute("Body") == nil and old:FindFirstChild("Torso") ~= nil and plain == 1, "sem o modelo, o corpo de sempre")
	t.eq(waited, 0, "ID 0 não espera")

	-- 2. com os modelos: um R15 que anda
	store.Parent = server
	for n, want in { look.People[2], look.People[3], look.People[2] } do
		local body = GuardBody.Build("Joalheria_" .. n, "Joalheria", n)
		t.eq(body:GetAttribute("Body"), want.Id, "reveza as pessoas do tipo")
	end
	local body = GuardBody.Build("Officer_2_1", "Novato", 1)
	local one = look.People[1]
	t.eq(body.Name, "Officer_2_1")
	t.eq(body:GetAttribute("Body"), one.Id)
	t.eq(body:GetAttribute("Outfit"), 1)
	t.eq(body:GetAttribute("Whole"), #body:GetDescendants(), "a tela sabe por quantas peças esperar")
	t.eq(plain, 1, "não pediu corpo ao Roblox")
	local root, humanoid = body.PrimaryPart, body:FindFirstChildOfClass("Humanoid")
	t.eq(root.Name, "HumanoidRootPart")
	t.check(humanoid ~= nil and humanoid:FindFirstChildOfClass("Animator") ~= nil, "Humanoid com Animator")
	local tall = one.Scale[1]
	t.check(math.abs(humanoid.HipHeight + root.Size.Y / 2 - look.Rig.Root * tall) < 1e-3, "de pé, a sola fica no chão")
	local joints, limbs, wear = 0, 0, body:FindFirstChild("Wear")
	for _, d in body:GetDescendants() do
		if d:IsA("Motor6D") then
			joints += 1
			local a, b = d.Part0.CFrame * d.C0, d.Part1.CFrame * d.C1
			t.check((a.Position - b.Position).Magnitude < 1e-3, d.Name .. " fechada em pé")
		elseif d:IsA("BasePart") then
			t.eq(d.CanCollide, d == root, d.Name .. ": só a raiz colide")
			t.eq(d.Massless, d ~= root, d.Name .. ": só a raiz pesa")
			t.eq(d.CanQuery, d.Parent == body, d.Name .. ": o tiro acerta o corpo, a roupa não conta")
			t.check(not d.Anchored, d.Name .. " solta")
			limbs += if d.Parent == body then 1 else 0
		end
	end
	t.eq(joints, #PedRig.Joints(look.Rig), "as juntas do R15")
	t.check(limbs >= 16 and body:FindFirstChild("Head") ~= nil, "cabeça e raiz são filhas diretas do modelo")
	t.eq(root.Transparency, 1)
	t.check(wear:FindFirstChild("HeadTouca") ~= nil and wear:FindFirstChild("HeadPompom") == nil, "o rótulo que não é dele (Skip) fica fora")
	t.eq(wear.HeadPisca.Transparency, 1, "o olho fechado nasce escondido")
	t.eq(wear.HeadBarra.Transparency, 1, "e a sobrancelha de bravo também")
	t.eq(wear.HeadQueixo.Transparency, 0)
	t.eq(GuardBody.LoadAnim(body), nil, "quem anima é a tela")
	GuardBody.SetPose(nil, "Walk", 1)
	t.eq(GuardBody.Build("Loja_Extra1", "Eletronicos", 9, "Extra"):GetAttribute("Body"), "Outro", "o reforço da câmera é outra pessoa")
	-- pescoço comprido: o Head vai, invisível, para onde está a cabeça de verdade; nada do que aparece sai do lugar, e o pescoço dobra no mesmo ponto
	local girl = GuardBody.Build("Officer_3_2", "Magrela", 1)
	t.check(girl.Head.Transparency == 1 and math.abs(girl.Head.Size.Y - 1.25) < 1e-4, "do tamanho da cabeça dela")
	t.check((girl.Head.CFrame.Position - body.Head.CFrame.Position - Vector3.new(0, 1.15, 0)).Magnitude < 1e-3, "no alto do pescoço")
	t.check((girl.Wear.HeadTouca.CFrame.Position - body.Wear.HeadTouca.CFrame.Position).Magnitude < 1e-3, "o que aparece fica onde estava")
	local neck, same = girl:FindFirstChild("Neck", true), body:FindFirstChild("Neck", true)
	t.check(((neck.Part1.CFrame * neck.C1).Position - (same.Part1.CFrame * same.C1).Position).Magnitude < 1e-3 and ((neck.Part0.CFrame * neck.C0).Position - (neck.Part1.CFrame * neck.C1).Position).Magnitude < 1e-3, "e o pescoço dobra no mesmo ponto")

	-- 3. desligado, ou faltando o modelo da pessoa: o de sempre
	Config.GuardLook.Crafted = false
	t.eq(GuardBody.Build("X", "Novato", 1):GetAttribute("Body"), nil)
	Config.GuardLook.Crafted = true
	local gear = store:FindFirstChild(one.Model)
	gear.Parent = nil
	t.eq(GuardBody.Build("X", "Novato", 1):GetAttribute("Body"), nil)
	-- com ID, e atrasado: espera um pouco, uma vez só
	Config.Models[one.Model] = 7
	GuardBody = load()
	waited = 0
	GuardBody.Build("X", "Novato", 1)
	t.check(waited >= Config.GuardLook.ModelWait and waited < Config.GuardLook.ModelWait + 1, "espera o modelo que tem ID")
	GuardBody.Build("Y", "Novato", 2)
	t.check(waited < Config.GuardLook.ModelWait + 1, "e o prazo é um só para todos")
	Config.Models[one.Model] = 0
	-- uma peça do corpo sumiu do modelo: volta ao de sempre, sem erro
	gear.Parent = store
	local kit = store:FindFirstChild(look.Body)
	for _, p in kit:GetChildren() do
		if string.find(p.Name, "^Tronco") then
			p.Parent = nil
		end
	end
	t.eq(load().Build("X", "Novato", 1):GetAttribute("Body"), nil, "modelo incompleto: a reserva")
	local function told(text: string): number -- (o Roblox de mentira não faz R15, e o GuardBody avisa a cada vez: esses não contam)
		local n = 0
		for _, line in warnings do
			n += if string.find(line, text, 1, true) then 1 else 0
		end
		return n
	end
	t.eq(told("não montou (fica o de sempre)"), 0, "e sem erro no caminho")

	---------------------------------------------------------------- a prova: no jogo de verdade eles têm de andar
	local rules = Config.GuardLook.Trial
	local trial = Crew.Trial(rules)
	for i = 1, 40 do
		t.eq(trial.Step("A", 0.2, i * 0.05, 0, 1), nil, "devagar demais: ainda não se sabe")
	end
	t.eq(trial.Step("B", 0.2, 10, 5, 1), nil)
	t.eq(trial.Step("B", 0.2, 10, 5 + rules.Go + 0.1, 0.1), nil, "arrastado no chão não é andar")
	t.eq(trial.Step("B", 0.2, 10, 5 + rules.Go + 0.1, 1), true, "um que anda em pé vale por todos")
	t.eq(trial.Step("A", 60, 0, 0, 1), true, "e não muda mais")
	trial = Crew.Trial(rules)
	t.eq(trial.Step("A", rules.For + 0.1, 0, 0, 1), nil, "um só travado pode ser um móvel no caminho")
	t.eq(trial.Step("A", rules.For + 0.1, 0, 0, 1), nil, "o mesmo não conta duas vezes")
	t.eq(trial.Step("B", rules.For + 0.1, 0, 0, 1), false, "dois, ninguém anda")
	-- no GuardBody: avisa quem manda neles, uma vez, e o próximo já sai no corpo de antes
	kit:Destroy()
	model(look.Body).Parent = store
	GuardBody = load()
	local a, b = GuardBody.Build("A", "Joalheria", 1), GuardBody.Build("B", "Joalheria", 2)
	local block = Instance.new("Model") -- o corpo de antes não faz prova
	local calls = 0
	GuardBody.OnFail(function() calls += 1 end)
	for _, m in { block, a, block, a, a } do
		GuardBody.Walked(m, a.PrimaryPart, rules.For + 0.1)
	end
	t.eq(calls, 0)
	GuardBody.Walked(b, b.PrimaryPart, rules.For + 0.1)
	GuardBody.Walked(b, b.PrimaryPart, rules.For + 0.1)
	t.eq(calls, 1)
	t.eq(GuardBody.Build("C", "Joalheria", 3):GetAttribute("Body"), nil, "o corpo de antes")
	t.eq(told("não saíram do lugar"), 1, "e fica escrito no registro do servidor")

	---------------------------------------------------------------- o jeito próprio e o que o corpo faz
	local kinds = { SwingA = true, SwingB = true, Fall = true, Ready = true }
	t.eq(Crew.Own(kinds, "Punch", 1), "SwingA")
	t.eq(Crew.Own(kinds, "Punch", 2), "SwingB")
	t.eq(Crew.Own(kinds, "Punch", 3), "SwingA", "um golpe de cada")
	t.eq(Crew.Own(kinds, "Dizzy", 5), "Fall")
	t.eq(Crew.Own(kinds, "DiveReady", 1), "Ready")
	t.eq(Crew.Own(kinds, "Panic", 1), nil, "quem não tem faz como todo mundo")
	t.eq(Crew.Own(kinds, "Carry", 1), nil)

	-- o chapéu: começa e acaba no lugar, nunca entra na cabeça, e as peças que pulam são da cabeça
	for _, name in Crew.Looks do
		local clips = t.require("ReplicatedStorage/Shared/" .. Crew.Clips[name])
		for _, person in Config[name].People do
			local most = 0
			for i = 0, 40 do
				local up = Crew.Hat(clips, person.Id, "Alert", i / 40)
				t.check(up >= 0, person.Id .. ": o chapéu não afunda")
				most = math.max(most, up)
			end
			local first, last = Crew.Hat(clips, person.Id, "Alert", 0), Crew.Hat(clips, person.Id, "Alert", 1)
			local tied = person.Id == "Posto2" or #(person.Hat or {}) == 0 -- (o lenço da Calibra é amarrado; a máscara do Trovão não sai)
			t.check((most > 0.15 or tied) and most < 1 and first < 0.02 and last < 0.02, ("%s: o susto levanta o chapéu e ele volta (%.2f)"):format(person.Id, most))
			for _, label in person.Hat do
				t.check(label:sub(1, 4) == "Head", person.Id .. ": " .. label .. " não é da cabeça")
			end
		end
	end

	local function pick(speed: number, now: string?, chasing: boolean?, tired: boolean?, look: string?): string
		return Crew.Pick({ Speed = speed, Chasing = chasing == true, Tired = tired == true, Now = now, Fast = Crew.Fast[look or "StaffLook"] })
	end
	for _, name in Crew.Looks do
		t.check(type(Crew.Fast[name]) == "number" and Crew.Clips[name] ~= nil, name .. ": a partir de que velocidade corre")
	end
	t.eq(pick(0), "Idle")
	t.eq(pick(0, "Idle", false, true), "Tired")
	t.eq(pick(Config.GuardAI.PatrolSpeed), "Walk", "passeando ele anda")
	t.eq(pick(Config.GuardAI.PatrolSpeed, "Run"), "Walk", "e larga a corrida quando volta a passear")
	t.eq(pick(Config.GuardAI.ReturnSpeed, "Walk"), "Run", "voltando para o posto, um trote: andando, as pernas não dariam conta")
	t.eq(pick(Config.Police.Patrol, "Walk", false, false, "PoliceLook"), "Walk", "a ronda da polícia é andando")
	t.eq(pick(Config.Police.Patrol, "Run", false, false, "PoliceLook"), "Walk", "mesmo depois de correr atrás de alguém")
	t.eq(pick(Config.Police.Speed[2], "Walk", true, false, "PoliceLook"), "Run")
	t.eq(pick(Config.Guards.SalvaVidas.Speed, "Walk", true), "Run")
	t.eq(pick(10, "Walk", true), "Run", "atrás de alguém é correndo, mesmo devagar")
	t.eq(pick(1.2, "Idle"), "Idle", "a folga: quase parado continua parado")
	t.eq(pick(0.6, "Walk"), "Walk", "e quem anda não para por um tropeço")
	t.eq(pick(7.4, "Run"), "Run", "a velocidade balançando em volta do limite não troca de passo")
	t.eq(pick(7.4, "Walk"), "Walk")
	t.eq(pick(0 / 0), "Idle", "velocidade sem sentido: parado")

	---------------------------------------------------------------- o nocaute que se vê até o fim, no mesmo tempo
	local back, total = Config.GuardAI.Back, Config.GuardAI.DownTime
	local sit = Crew.Down(back, total)
	t.check(sit > 5 and sit + back.Up < total * 0.55, "sobra quase metade do tempo para voltar a pé")
	t.eq(Crew.Pace(back, 5, 10), back.Speed, "perto: devagar, tonto")
	t.check(math.abs(Crew.Pace(back, 100, 11) - 10) < 1e-6, "mais longe: chega um instante antes de valer de novo")
	t.eq(Crew.Pace(back, 900, 11), back.Fast, "longe demais: nunca passa disto")
	t.eq(Crew.Pace(back, 30, 0), back.Fast)

	---------------------------------------------------------------- o modelo atrasa, e os do mesmo tipo esperam juntos: cada um já com a sua cara
	fake.Models = setmetatable({ [look.Body] = 1, [look.People[2].Model] = 1, [look.People[3].Model] = 1 }, { __index = Config.Models })
	store.Parent = nil
	GuardBody = load()
	slow = true
	local threads, faces = {}, {}
	for n = 1, 2 do
		threads[n] = coroutine.create(function()
			faces[n] = GuardBody.Build("Joalheria_" .. n, "Joalheria", n):GetAttribute("Body")
		end)
		coroutine.resume(threads[n])
	end
	t.check(faces[1] == nil and faces[2] == nil, "os dois esperam o modelo")
	store.Parent = server
	for n = 1, 2 do
		local ok, err = coroutine.resume(threads[n])
		t.check(ok, tostring(err))
	end
	slow = false
	t.eq(faces[1], look.People[2].Id, "o primeiro é um")
	t.eq(faces[2], look.People[3].Id, "e o segundo é outro, mesmo com o modelo atrasado")

	-- a prova falha enquanto um deles ainda espera o modelo: ele também sai no corpo de antes
	GuardBody = load()
	local first, second = GuardBody.Build("A", "Joalheria", 1), GuardBody.Build("B", "Joalheria", 2)
	t.check(first:GetAttribute("Body") ~= nil and second:GetAttribute("Body") ~= nil, "os dois primeiros são dos feitos no Blender")
	fake.Models = setmetatable({ [look.Body] = 1, [one.Model] = 1 }, { __index = Config.Models })
	local late = store:FindFirstChild(one.Model)
	late.Parent = nil
	slow = true
	local body: any = "esperando"
	local thread = coroutine.create(function()
		body = GuardBody.Build("C", "Novato", 1):GetAttribute("Body")
	end)
	coroutine.resume(thread)
	t.eq(body, "esperando", "o terceiro espera o modelo")
	for _, m in { first, second } do
		GuardBody.Walked(m, m.PrimaryPart, rules.For + 0.1)
	end
	late.Parent = store
	local ok, err = coroutine.resume(thread)
	slow = false
	t.check(ok, tostring(err))
	t.eq(body, nil, "a prova falhou enquanto ele esperava: no corpo de antes, como os outros")
end
