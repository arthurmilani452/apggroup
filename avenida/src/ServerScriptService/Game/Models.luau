--[[
	Models: os modelos 3D do Blender (avenida/art/blender) dentro do jogo.
	- Init carrega cada Config.Models[nome] que tiver ID (InsertService:LoadAsset, em pcall) para
	  ReplicatedStorage > Models3D com esse nome (os de ModelNames.ServerOnly, as esteiras dos níveis e o povo da rua, para ServerStorage >
	  Models3D: a tela de cada jogador só recebe as que estão no mapa). Se já existir um modelo com o mesmo nome (importado à mão
	  no Studio), ele vale e o ID é ignorado. Os pedidos saem todos juntos (um por thread) e o Init espera no
	  máximo Config.ModelsLoad.Wait segundos: um asset lento não segura a partida (o que chegar depois do prazo
	  ainda entra em Models3D, para quem montar depois). Um LoadAsset que falha tenta de novo (ModelNames.Retry:
	  Config.ModelsLoad.Retries vezes, esperando RetryDelay s e depois o dobro); só a última falha avisa.
	- Depois prepara os modelos do Blender que estiverem em Models3D (enviados ou importados à mão):
	  pinta cada MeshPart pela cor do nome ("Body_3D8BFF", "Light_2EE6D6_Neon"; no Natal, com a neve do
	  NatalRules.SnowColor nas folhas e nos telhados), põe o pivô no centro da
	  caixa do modelo e ajusta o tamanho ao da peça que ele troca (cofre, pistões, malote).
	O Main liga este sistema antes dos outros: o PlotBuilder, o Carry, o Shops e o WeaponBuilder já acham
	os modelos prontos em Models3D e trocam as peças pelo nome, sem mudar nada neles.
	- Os modelos de um tema da Praça do mês que não vale agora (PlazaMonthRules.Asleep) nem são pedidos: fora da época não ocupam o servidor
	  nem a memória do celular.
	- Models.Show(nome) -> um modelo que só o servidor tem vai para as telas (Models3D). false = não existe; nil = ainda não chegou do Roblox (peça de novo)
	- Models.Natal() -> este servidor liga o Natal? Decidido uma vez só, na primeira pergunta (a pintura): a neve dos modelos e o
	  cenário do Game/Natal nunca discordam, mesmo num servidor que liga na virada da data.
]]

local InsertService = game:GetService("InsertService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local Costume = require(ReplicatedStorage.Shared.Costume)
local ModelNames = require(ReplicatedStorage.Shared.ModelNames)
local NatalRules = require(ReplicatedStorage.Shared.NatalRules)
local PlazaMonthRules = require(ReplicatedStorage.Shared.PlazaMonthRules)

local Models = {}

local natal: boolean? = nil

function Models.Natal(): boolean
	if natal == nil then
		natal = NatalRules.Active(Config.Natal, os.time())
	end
	return natal :: boolean
end

local function folder(place: Instance): Folder
	local found = place:FindFirstChild("Models3D")
	if found and found:IsA("Folder") then
		return found
	end
	local created = Instance.new("Folder")
	created.Name = "Models3D"
	created.Parent = place
	return created
end

-- LoadAsset devolve um Model com o conteúdo do asset dentro; um Model só dentro dele vira o modelo
local function unwrap(container: Model): Model
	local children = container:GetChildren()
	if #children == 1 and children[1]:IsA("Model") then
		local inner = children[1] :: Model
		inner.Parent = nil
		container:Destroy()
		return inner
	end
	return container
end

local function load(target: Folder, name: string, id: number)
	if target:FindFirstChild(name) then
		return -- o importado à mão vale
	end
	-- falha passageira (limite de pedidos, rede): tenta de novo, com espera dobrando (ModelNames.Retry)
	local ok, result = ModelNames.Retry(function()
		local done, asset = pcall(InsertService.LoadAsset, InsertService, id)
		return done and typeof(asset) == "Instance", asset
	end, Config.ModelsLoad, task.wait)
	if not ok then
		warn(("[Models] %s (%d) não carregou depois de %d tentativas: %s"):format(name, id, 1 + Config.ModelsLoad.Retries, tostring(result)))
		return
	end
	if target:FindFirstChild(name) then
		result:Destroy() -- enquanto tentava, um importado à mão entrou: ele vale
		return
	end
	local model = unwrap(result :: Model)
	for _, d in model:GetDescendants() do
		if d:IsA("LuaSourceContainer") then
			d:Destroy() -- nada de scripts vindos de modelos enviados
		end
	end
	model.Name = name
	model.Parent = target
end

local function paint(model: Instance)
	local parts: { BasePart } = {}
	if model:IsA("BasePart") then
		table.insert(parts, model)
	end
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			table.insert(parts, d)
		end
	end
	for _, part in parts do
		local hex, materialName = ModelNames.Parse(part.Name)
		if hex then
			local label = string.match(part.Name, "^(.-)_%x%x%x%x%x%x") or ""
			local snowy = if Models.Natal() then NatalRules.SnowColor(model.Name, label, hex) else nil
			part.Color = Color3.fromHex(snowy or hex)
			-- nome de material inválido dá erro ao indexar o Enum: vira SmoothPlastic
			local ok, material = pcall(function()
				return (Enum.Material :: any)[materialName or "SmoothPlastic"]
			end)
			part.Material = if ok and typeof(material) == "EnumItem" then material else Enum.Material.SmoothPlastic
		end
	end
end

-- pivô no centro da caixa (o PlotBuilder e o WeaponBuilder põem o pivô no centro da peça que trocam)
local function center(model: Model)
	local box = model:GetBoundingBox()
	local pivot = CFrame.new(box.Position)
	local primary = model.PrimaryPart
	if primary then
		primary.PivotOffset = primary.CFrame:ToObjectSpace(pivot)
	else
		model.WorldPivot = pivot
	end
end

local function fit(model: Model, target: number)
	local _, size = model:GetBoundingBox()
	local scale = ModelNames.FitScale(math.max(size.X, size.Y, size.Z), target)
	if scale ~= 1 then
		model:ScaleTo(model:GetScale() * scale)
	end
end

function Models.Prepare(model: Instance, size: number?)
	paint(model)
	if model:IsA("Model") then
		center(model)
		if size then
			fit(model, size)
			center(model)
		end
	end
end

local function prepare(target: Folder, name: string, size: number?)
	local model = target:FindFirstChild(name)
	if model then
		local ok, err = pcall(Models.Prepare, model, size)
		if not ok then
			warn("[Models] " .. name .. " não ficou pronto:", err)
		end
	end
end

-- um modelo guardado só no servidor passa a chegar às telas (a loja das armas pede o degrau que a pessoa está olhando). false = não existe;
-- nil = tem ID e ainda não chegou: com um "não existe" a tela não perguntava mais, e ficava na arma pintada até a pessoa sair do jogo
function Models.Show(name: string): boolean?
	local shared, server = folder(ReplicatedStorage), folder(ServerStorage)
	if shared:FindFirstChild(name) then
		return true
	end
	local hidden = server:FindFirstChild(name)
	if hidden then
		hidden:Clone().Parent = shared
		return true
	end
	return if #ModelNames.Ids(Config.Models, name) > 0 then nil else false
end

function Models.Init()
	local shared, server = folder(ReplicatedStorage), folder(ServerStorage)
	local names = {}
	local asleep = PlazaMonthRules.Asleep(Config.PlazaMonth, Config.Natal, Costume.Pieces, os.time())
	for name in Config.Models do
		if ModelNames.Redone(Config.Models, name) then
			continue -- o de antes: ninguém o usa
		end
		if not asleep[name] then
			table.insert(names, name)
		end
	end
	table.sort(names)
	local sizes = ModelNames.FitSizes(Config)
	-- os modelos importados à mão (já em Models3D) ficam prontos na hora; os por ID carregam juntos, cada um na sua
	-- thread, e ficam prontos assim que chegam
	local pending = 0
	for _, name in names do
		local ids = ModelNames.Ids(Config.Models, name)
		local target = if ModelNames.ServerOnly(name) and not shared:FindFirstChild(name) then server else shared -- (o importado à mão fica onde está)
		if #ids > 0 and not target:FindFirstChild(name) then
			pending += 1
			task.spawn(function()
				for _, id in ids do -- o dele; se não vier, o de antes no lugar (ModelNames.Ids)
					local ok, err = pcall(load, target, name, id)
					if ok then
						break
					end
					warn("[Models] " .. name .. " falhou:", err)
				end
				prepare(target, name, sizes[name])
				pending -= 1
			end)
		else
			prepare(target, name, sizes[name])
		end
	end
	local started = os.clock()
	while pending > 0 and os.clock() - started < Config.ModelsLoad.Wait do
		task.wait(0.1)
	end
	if pending > 0 then
		warn(("[Models] %d modelos ainda carregando depois de %d s: a partida segue com as peças"):format(pending, Config.ModelsLoad.Wait))
	end
end

return Models
