--[[
	Scenes (ModuleScript em StarterPlayer > StarterPlayerScripts): as cenas curtas que reagem ao jogo, num lugar só. O ClientMain só conhece este
	módulo. Cada cena é um módulo à parte, e um erro numa não derruba as outras:
	  BaseUp     melhorou a base: a peça antiga treme e some, a nova cai do céu
	  MugShot    a foto da delegacia de quem caiu com o malote
	  VaultCam   a câmera de segurança (alguém abriu o seu cofre) e a luz do cofre no rosto de quem abriu
	  Crowd      o povo reage ao alarme: atendente de mãos para o alto, pedestre correndo, o caramelo latindo
	  LiveBody   o boneco vivo: parado, na ponta dos pés, sem fôlego, caindo rolando
	  Cheer      a comemoração da entrega, conforme o valor
	  ZoneTitle  o nome da zona na primeira vez
	Cada módulo pode ter Start() (roda uma vez) e On = { [tipo] = função(dados) } (os tipos do Remotes.Event).
	  Scenes.Start()
	  Scenes.On(tipo, dados)
]]

local Scenes = {}

local NAMES = { "BaseUp", "MugShot", "VaultCam", "Crowd", "LiveBody", "Cheer", "ZoneTitle" }
local loaded: { [string]: any } = {}
local started = false

for _, name in NAMES do
	local module = script.Parent:FindFirstChild(name)
	if module then
		local ok, result = pcall(require, module)
		if ok then
			loaded[name] = result
		else
			warn("[Scenes]", name, result)
		end
	end
end

function Scenes.Start()
	if started then
		return
	end
	started = true
	for name, module in loaded do
		if module.Start then
			task.spawn(function()
				local ok, err = pcall(module.Start)
				if not ok then
					warn("[Scenes]", name, err)
				end
			end)
		end
	end
end

function Scenes.On(kind: string, data: any)
	for name, module in loaded do
		local handler = module.On and module.On[kind]
		if handler then
			task.spawn(function()
				local ok, err = pcall(handler, data)
				if not ok then
					warn("[Scenes]", name, kind, err)
				end
			end)
		end
	end
end

return Scenes
