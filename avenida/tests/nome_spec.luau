--[[
	O nome e o cargo sempre ACIMA da cabeça, do cabelo, do chapéu e da coroa (dono do jogo, 29/12, com foto: "ficam por dentro da cabeça").
	Shared/HeadTop e StarterPlayerScripts/NameLift de verdade, em cima de corpos montados com as instâncias do @lune/roblox. O Game/NameTag (servidor) é
	conferido no servidor do Roblox (tools/smoke/adm_check.py); aqui, só as contas dele.
]]
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local CFrame, Vector3, Instance = roblox.CFrame, roblox.Vector3, roblox.Instance

return function(t)
	t.env.CFrame, t.env.Vector3 = CFrame, Vector3
	local HeadTop = t.require("ReplicatedStorage/Shared/HeadTop")
	local Config = t.require("ReplicatedStorage/Shared/Config")
	local T = t.require("ReplicatedStorage/Shared/AdminRules").Numbers.Tag

	local function part(name: string, parent: any, size: any, at: any): any
		local p = Instance.new("Part")
		p.Name, p.Size, p.CFrame, p.Parent = name, size, at, parent
		return p
	end
	local HEAD = CFrame.new(10, 4.5, -3) * CFrame.Angles(0, 0.8, 0)
	local function body(): (any, any)
		local character = Instance.new("Model")
		return character, part("Head", character, Vector3.new(1.2, 1.2, 1.2), HEAD)
	end
	local function wear(character: any, size: any, at: any, tilt: any?): any
		local thing = Instance.new("Accessory")
		thing.Parent = character
		return part("Handle", thing, size, HEAD * CFrame.new(at) * (tilt or CFrame.new()))
	end

	---------------------------------------------------------------- o topo do que há na cabeça
	local character, head = body()
	t.check(math.abs(HeadTop.Of(character, head, T.Tall) - 0.6) < 1e-4, "careca: o alto da cabeça")
	wear(character, Vector3.new(1.6, 1.4, 1.6), Vector3.new(0, 0.5, 0.1))
	t.check(math.abs(HeadTop.Of(character, head, T.Tall) - 1.2) < 1e-4, "cabelo")
	wear(character, Vector3.new(4, 5, 0.6), Vector3.new(0, -1, 1.1))
	wear(character, Vector3.new(1, 2, 1), Vector3.new(1.6, 0.4, 0))
	t.check(math.abs(HeadTop.Of(character, head, T.Tall) - 1.2) < 1e-4, "asa nas costas e bicho no ombro não contam")
	wear(character, Vector3.new(0.4, 2, 0.4), Vector3.new(0, 1.4, 0), CFrame.Angles(0, 0, math.rad(90)))
	t.check(math.abs(HeadTop.Of(character, head, T.Tall) - 1.6) < 1e-3, "chapéu deitado: conta a altura de verdade, não a da peça em pé")
	local ghost = wear(character, Vector3.new(1, 3, 1), Vector3.new(0, 1.5, 0))
	ghost.Transparency = 1
	t.check(math.abs(HeadTop.Of(character, head, T.Tall) - 1.6) < 1e-3, "o cabelo que a fantasia escondeu não conta")
	local costume = Instance.new("Folder")
	costume.Name, costume.Parent = "Fantasia", character
	part("Orelha", costume, Vector3.new(1, 1, 1), HEAD * CFrame.new(0, 1.5, 0))
	t.check(math.abs(HeadTop.Of(character, head, T.Tall) - 2) < 1e-3, "a fantasia da loja conta")
	wear(character, Vector3.new(1, 30, 1), Vector3.new(0, 14, 0))
	t.check(math.abs(HeadTop.Of(character, head, T.Tall) - 0.6 - T.Tall) < 1e-3, "chapéu gigante: a etiqueta não vai para o céu")

	---------------------------------------------------------------- na tela: por cima da coroa, na cabeça de agora
	local people, crown = {}, {}
	local me = { Name = "Eu", UserId = 1 }
	local shared = { HeadTop = HeadTop, AdminRules = { Numbers = { Tag = T } } }
	local function node(find: (string) -> any): any
		return { WaitForChild = function(_, name) return find(name) end }
	end
	local services: any = {
		Players = { LocalPlayer = me, GetPlayers = function() return people end },
		ReplicatedStorage = node(function() return node(function(name) return { Module = shared[name] } end) end),
		Workspace = {},
	}
	local NameLift = luau.load(t.readFile("avenida/src/StarterPlayer/StarterPlayerScripts/NameLift.luau"), {
		debugName = "NameLift",
		environment = setmetatable({
			game = { GetService = function(_, name) return services[name] end },
			script = { Parent = node(function() return { Module = { Worn = function(id) return crown[id] or {} end } } end) },
			require = function(at) return at.Module end,
			CFrame = CFrame, Vector3 = Vector3,
		}, { __index = getfenv() }) :: any,
	})()
	local function tagged(kind: string): any
		local model, top = body()
		local gui = Instance.new("BillboardGui")
		gui.Name, gui.Parent = "NameTag", model
		gui:SetAttribute("Kind", kind)
		return { Name = "Ze", UserId = 7, Character = model }, gui, top
	end
	local who, gui, top = tagged("Vip")
	NameLift.Fit(who)
	t.eq(gui.Adornee, top, "presa na cabeça")
	t.check(math.abs(gui.StudsOffsetWorldSpace.Y - (0.6 + T.Air)) < 0.03, "careca: logo acima da cabeça")
	local jewel = part("Coroa", nil, Vector3.new(1.3, 0.9, 1.3), HEAD * CFrame.new(0, 1, 0) * CFrame.Angles(0, 0, math.rad(7)))
	crown[7] = { jewel }
	NameLift.Fit(who)
	local high = HeadTop.Reach(top.CFrame, jewel)
	t.check(high > 1.45 and math.abs(gui.StudsOffsetWorldSpace.Y - high - T.Air) < 0.03, "ganhou a coroa: o nome sobe para cima dela")
	crown[7] = nil
	NameLift.Fit(who)
	t.check(math.abs(gui.StudsOffsetWorldSpace.Y - (0.6 + T.Air)) < 0.03, "perdeu a coroa: desce")
	top:Destroy()
	local new = part("Head", who.Character, Vector3.new(1.4, 1.6, 1.4), HEAD)
	NameLift.Fit(who)
	t.eq(gui.Adornee, new, "o Roblox trocou a cabeça: a etiqueta vai para a nova")
	t.check(math.abs(gui.StudsOffsetWorldSpace.Y - (0.8 + T.Air)) < 0.03, "na altura da nova")
	new:Destroy()
	NameLift.Fit(who) -- sem cabeça (caindo aos pedaços): nada quebra
	NameLift.Fit({ Name = "Ninguem", UserId = 9 })

	---------------------------------------------------------------- as contas do servidor: o pé da etiqueta na altura, e nunca o meio
	local server = t.readFile("avenida/src/ServerScriptService/Game/NameTag.luau")
	t.check(string.find(server, "gui.SizeOffset = Vector2.new(0, 0.5)", 1, true) ~= nil, "o pé da etiqueta é que fica na altura: de longe e de perto ela não entra na cabeça")
	local function wide(studs: number, tall: number): number -- a largura na tela de `tall` pontos de altura, a tantos studs da câmera (70 graus)
		return math.min(T.W, T.W * (1 - T.Keep) / T.Stud * tall / 2 / math.tan(math.rad(35)) / studs + T.W * T.Keep)
	end
	t.check(wide(6, 720) == T.W and wide(12, 720) > 0.97 * T.W, "de perto, o tamanho inteiro, e nunca mais que ele")
	t.check(wide(46, 720) < 0.55 * T.W and wide(100, 720) < 0.42 * T.W and wide(12, 390) < 0.72 * T.W, "de longe, e no celular, encolhe")
	t.check(T.Air > 0 and T.Tall > 2 * Config.CrownLook.Head.Tall and T.Check <= 0.3, "o ar, a altura e o relógio")
end
