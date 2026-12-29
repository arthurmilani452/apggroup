--[[
	WorldSigns (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Placas no mundo (BillboardGui só na tela do jogador, AlwaysOnTop desligado):
	  • terreno: o nome do dono (dourado para quem tem o VIP) em cima da casa, no attachment Sign. O tamanho é em studs: de longe ele encolhe junto
	    com a base. Só de perto aparecem o cofre e "protegida 2:31" / "escudo de novato", embaixo do nome, e "terreno livre" no que está vazio
	  • caixa da loja e pedestal do golpe grande (o museu): "Reabre em 0:42", só para você (pelo Cooldowns do State)
	  • placas do builder (SurfaceGui no mundo): todo TextLabel com o atributo TextKey ganha o texto no idioma do
	    jogador (Locale.T); sem a chave nos Strings fica o texto que o builder escreveu
	  • nomes em letras 3D (os arcos das zonas e os letreiros das lojas): o modelo traz uma malha por idioma, com o rótulo
	    terminado em Pt ou En (NomePt_FFC83D, NomeEn_FFC83D; art/blender/Letras3D.py); aqui fica à vista só a do idioma do
	    jogador, a outra vai para Transparency 1 (localizeMesh, Shared/SignRules). Para usar em outra placa: o rótulo no fim
	    certo e, na âncora, Alpha_<Rótulo>En = 1 (sem a tela, vale o português). Nada flutua em cima dos arcos
	  • o prédio que já estava no jogo só com a letra em português (quatro lojinhas e o museu) tem o nome em inglês numa âncora irmã
	    (NomeIngles, builder/nomes_ingles.py). Quem lê em inglês deixa de ver a letra antiga assim que a nova chega (coverOld); se
	    ela não chegar, o nome de sempre continua no prédio
	  • tela da esteira de cada base (o SurfaceGui TreadmillScreen que o PlotBuilder põe na Console; parte D): "ESTEIRA 3 ·
	    Nv. 12" e a barra do nível com "Velocidade 18,4", pelos atributos Tier, Level e Bar que o servidor (Treadmill) publica
	    no modelo Treadmill; o Built é refeito a cada compra, então a tela nova é achada pelo DescendantAdded
	Um laço a cada Config.Signs.Tick atualiza os textos (só troca o texto se mudou); as placas são filhas das peças
	do mundo, então somem junto com elas.
	  • WorldSigns.Start()
	  • WorldSigns.SetSnapshot(snapshot)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Format = require(Shared:WaitForChild("Format"))
local Locale = require(Shared:WaitForChild("Locale"))
local SignRules = require(Shared:WaitForChild("SignRules"))
local TreadmillLook = require(Shared:WaitForChild("TreadmillLook"))
local TreadmillRules = require(Shared:WaitForChild("TreadmillRules"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local WorldSigns = {}

local S = Config.Signs
local C = UI.Colors
local VIP_GOLD = Color3.fromHex(Config.Store.Vip.Gold)
local updaters: { { Gui: Instance, Update: () -> () } } = {}
local snapshot: { [string]: any }? = nil
local started = false

local function setText(label: TextLabel, text: string)
	if label.Text ~= text then
		label.Text = text
	end
end

-- cartão escuro arredondado dentro de um BillboardGui; devolve a placa e o cartão
-- anchorY: 0.5 = a placa fica acima do ponto, -0.5 = abaixo, 0 = centrada
local function board(adornee: Instance, name: string, w: number, h: number, maxDistance: number, anchorY: number, offset: Vector3?): (BillboardGui, Frame)
	local gui = UI.create("BillboardGui", {
		Name = name,
		Adornee = adornee,
		Size = UDim2.fromOffset(w, h),
		SizeOffset = Vector2.new(0, anchorY),
		StudsOffsetWorldSpace = offset or Vector3.zero,
		MaxDistance = maxDistance,
		AlwaysOnTop = false,
		LightInfluence = 0,
		ResetOnSpawn = false,
	})
	local card = UI.create("Frame", {
		Size = UDim2.fromScale(1, 1),
		BackgroundColor3 = C.Panel,
		Skin = false, -- no mundo, a placa corta o que passa da beira
		Parent = gui,
	}, { UI.corner(S.Radius), UI.border(C.Dark, 3) })
	return gui, card
end

local function register(gui: Instance, update: () -> ())
	table.insert(updaters, { Gui = gui, Update = update })
	update()
end

local function nowTime(): number
	return workspace:GetServerTimeNow()
end

---------------------------------------------------------------------
-- Terrenos
---------------------------------------------------------------------
local function buildPlot(plot: Model)
	local anchors = plot:WaitForChild("Anchors", 15)
	local sign = anchors and anchors:WaitForChild("Sign", 15)
	if not (anchors and sign and anchors:IsA("BasePart") and sign:IsA("Attachment")) then
		return
	end
	if anchors:FindFirstChild("OwnerSign") then
		return
	end

	-- um texto solto no mundo, sem caixa, com o tamanho em studs (e mais um tanto em px, igual de perto e de longe: Least)
	local function words(name: string, size: { number }, far: number, anchorY: number): (BillboardGui, TextLabel)
		local gui = UI.create("BillboardGui", {
			Name = name, Adornee = sign, Size = UDim2.fromScale(size[1], size[2]), SizeOffset = Vector2.new(0, anchorY), MaxDistance = far, AlwaysOnTop = false, LightInfluence = 0, ResetOnSpawn = false,
		})
		return gui, UI.label({ Name = "Text", Size = UDim2.fromScale(1, 1), Font = UI.TitleFont, Text = "", Parent = gui })
	end
	local P = S.Plot
	local ownerGui, ownerLabel = words("OwnerSign", P.Name, P.Far, 0.5)
	local detailGui, vaultLabel = words("DetailSign", P.Detail, P.Near, -0.5)
	vaultLabel.Size, vaultLabel.TextColor3 = UDim2.fromScale(1, 0.5), C.Gold
	local shieldLabel = UI.label({ Name = "Shield", Position = UDim2.fromScale(0, 0.5), Size = UDim2.fromScale(1, 0.42), Font = UI.TitleFont, TextColor3 = C.Teal, Text = "", Parent = detailGui })
	ownerGui.Parent, detailGui.Parent = anchors, anchors

	register(ownerGui, function()
		local owned = (tonumber(plot:GetAttribute("Owner")) or 0) > 0
		local name = plot:GetAttribute("OwnerName")
		local rival = plot:GetAttribute("Rival") -- a casa vaga em que mora um ladrão rival (Game/Rivals)
		setText(ownerLabel, if owned and type(name) == "string" and name ~= "" then name elseif rival then Locale.T("RIVAL_" .. tostring(rival)) else UI.upper(Locale.T("SIGN_FREE")))
		local owner = if owned then Players:GetPlayerByUserId(plot:GetAttribute("Owner")) else nil
		local golden = owner ~= nil and (owner:GetAttribute("Vip") == true or owner:GetAttribute("Rebirths") ~= nil) -- VIP, ou quem já limpou a ficha
		ownerLabel.TextColor3 = if golden then VIP_GOLD elseif owned then C.White else C.TextSoft
		ownerGui.MaxDistance = if owned then P.Far else P.Near
		detailGui.Enabled = owned
		-- o contorno é em pixels e não encolhe sozinho: fica na proporção da letra, para o nome não virar um borrão de longe
		local camera = workspace.CurrentCamera
		local far = if camera then math.max(1, (camera.CFrame.Position - sign.WorldPosition).Magnitude) else P.Far
		local least = P.Least * math.clamp((if camera then camera.ViewportSize.Y else 720) / 720, 0.8, 1.6) / P.Name[2]
		for gui, size in { [ownerGui] = P.Name, [detailGui] = P.Detail } do
			local new = UDim2.new(size[1], math.round(size[1] * least), size[2], math.round(size[2] * least))
			if gui.Size ~= new then
				gui.Size = new
			end
		end
		for _, label in { ownerLabel, vaultLabel, shieldLabel } do
			(label:FindFirstChildOfClass("UIStroke") :: UIStroke).Thickness = math.clamp(P.Stroke / far, 0.5, 4)
		end
		if not owned then
			return
		end
		-- a casa de um vizinho que está fora do jogo (Game/Neighbors): quanto ele tem não se mostra a ninguém
		setText(vaultLabel, if plot:GetAttribute("Away") == true then "" else UI.upper(Locale.T("SIGN_VAULT", { amount = Format.Short(tonumber(plot:GetAttribute("Vault")) or 0) })))
		local now = nowTime()
		local protectedLeft = (tonumber(plot:GetAttribute("ProtectedUntil")) or 0) - now
		local shieldLeft = (tonumber(plot:GetAttribute("ShieldUntil")) or 0) - now
		setText(shieldLabel, UI.upper(if protectedLeft > 0
			then Locale.T("SIGN_PROTECTED", { time = Locale.Time(protectedLeft) })
			elseif shieldLeft > 0 then Locale.T("SIGN_SHIELD", { time = Locale.Time(shieldLeft) })
			else ""))
	end)
end

---------------------------------------------------------------------
-- Caixas das lojas (tempo para reabrir, só para você)
---------------------------------------------------------------------
local function buildRegister(shopId: string, registerPart: BasePart, height: number)
	if registerPart:FindFirstChild("ReopenSign") then
		return
	end
	local r = S.Register
	local gui, card = board(registerPart, "ReopenSign", r.W, r.H, S.RegisterMax, 0, Vector3.new(0, height, 0))
	local label = UI.label({ Size = UDim2.new(1, -16, 1, -8), Position = UDim2.fromOffset(8, 4), Text = "", TextColor3 = C.Orange, Parent = card })
	gui.Enabled = false
	gui.Parent = registerPart
	register(gui, function()
		local cooldowns = snapshot and snapshot.Cooldowns
		local reopenAt = if type(cooldowns) == "table" then tonumber(cooldowns[shopId]) else nil
		local left = if reopenAt then reopenAt - nowTime() else 0
		if left > 0 then
			setText(label, Locale.T("SIGN_REOPEN", { time = Locale.Time(left) }))
			gui.Enabled = true
		else
			gui.Enabled = false
		end
	end)
end

---------------------------------------------------------------------
-- Telas das esteiras (parte D): o texto e a barra pelos atributos do modelo Treadmill
---------------------------------------------------------------------
local function buildTreadmillScreen(gui: Instance)
	local panel = gui:WaitForChild("Panel", 10)
	local title = panel and panel:WaitForChild("Title", 10)
	local bar = panel and panel:WaitForChild("Bar", 10)
	local fill = bar and bar:WaitForChild("Fill", 10)
	local speed = bar and bar:WaitForChild("Speed", 10)
	local model = gui.Parent and gui.Parent.Parent -- TreadmillScreen -> Console -> Treadmill
	if not (model and title and fill and speed and title:IsA("TextLabel") and speed:IsA("TextLabel") and fill:IsA("GuiObject")) then
		return
	end
	register(gui, function()
		local level = math.floor(tonumber(model:GetAttribute("Level")) or 0)
		local skin = model:GetAttribute("Skin") or "" -- o nome é o do modelo que entrou de verdade
		setText(title :: TextLabel, Locale.T("TREADMILL_TITLE", { name = Locale.T(TreadmillLook.NameKey(TreadmillLook.Stage(level), nil, skin)), level = level }))
		local plot = model:FindFirstAncestor("Built") -- Treadmill -> Built -> o terreno, que diz o nível da base
		local base = plot and plot.Parent and tonumber(plot.Parent:GetAttribute("BaseLevel"))
		local value = Format.Digits(TreadmillRules.Shown(TreadmillRules.Speed(level), base or 1), if Locale.Language() == "pt" then "." else ",")
		setText(speed :: TextLabel, Locale.T(if TreadmillRules.Need(level) == nil then "TREADMILL_SPEED_MAX" else "TREADMILL_SPEED", { speed = value }))
		local size = UDim2.fromScale(TreadmillRules.Progress(level, tonumber(model:GetAttribute("Bar")) or 0), 1)
		if (fill :: GuiObject).Size ~= size then
			(fill :: GuiObject).Size = size
		end
	end)
end

local function treadmillScreen(obj: Instance)
	if obj.Name == "TreadmillScreen" and obj:IsA("SurfaceGui") then
		task.spawn(buildTreadmillScreen, obj) -- os filhos podem chegar depois (WaitForChild)
	end
end

---------------------------------------------------------------------
-- Placas do builder (TextKey)
---------------------------------------------------------------------
local function localizeLabel(obj: Instance)
	if not obj:IsA("TextLabel") then
		return
	end
	local key = obj:GetAttribute("TextKey")
	if type(key) ~= "string" or key == "" then
		return
	end
	local text = Locale.T(key)
	if text ~= key then -- Locale.T devolve a própria chave quando ela não existe: fica o texto do builder
		obj.Text = text
	end
end

-- o nome em letras 3D: cada pessoa vê a malha do idioma dela
local function localizeMesh(obj: Instance)
	if not obj:IsA("MeshPart") then
		return
	end
	local transparency = SignRules.Transparency(obj.Name, Locale.Language())
	if transparency and obj.Transparency ~= transparency then
		obj.Transparency = transparency
	end
end

-- a letra antiga some (só na tela de quem lê em inglês) quando o modelo do nome em inglês está na âncora irmã. As duas trocas chegam em
-- qualquer ordem: o laço das placas olha de novo até achar a peça
local function coverOld(obj: Instance)
	if Locale.Language() ~= "en" or not obj:IsA("Model") then
		return
	end
	local sibling, labels = SignRules.Covers(obj:GetAttribute("Covers"))
	if not (sibling and labels) then
		return
	end
	local done: Instance? = nil
	register(obj, function()
		local old = if obj:FindFirstChild("Model3D") and obj.Parent then obj.Parent:FindFirstChild(sibling) else nil
		local clone = old and old:FindFirstChild("Model3D")
		if not clone or clone == done then
			return
		end
		local missing = table.clone(labels)
		for _, part in clone:GetDescendants() do
			local label = if part:IsA("MeshPart") then SignRules.Label(part.Name) else nil
			if label and labels[label] then
				part.Transparency = 1
				missing[label] = nil
			end
		end
		if next(missing) == nil then
			done = clone
		end
	end)
end

local function localize(obj: Instance)
	local ok, err = pcall(localizeLabel, obj)
	if not ok then
		warn("[WorldSigns] TextKey:", err)
	end
	localizeMesh(obj)
	coverOld(obj)
	treadmillScreen(obj)
end

local function localizeWorld()
	for _, obj in workspace:GetDescendants() do
		localize(obj)
	end
	workspace.DescendantAdded:Connect(localize)
end

---------------------------------------------------------------------
-- Montagem e laço
---------------------------------------------------------------------
local function watch(parent: Instance?, build: (Instance) -> ())
	if not parent then
		return
	end
	for _, child in parent:GetChildren() do
		task.spawn(build, child)
	end
	parent.ChildAdded:Connect(function(child)
		task.spawn(build, child)
	end)
end

function WorldSigns.SetSnapshot(s: any)
	if type(s) == "table" then
		snapshot = s
	end
end

function WorldSigns.Start()
	if started then
		return
	end
	started = true
	localizeWorld()
	local plots = workspace:WaitForChild("Plots", 30)
	watch(plots, function(plot)
		if plot:IsA("Model") then
			buildPlot(plot)
		end
	end)
	for name, height in { Shops = S.Register.Height, SmallShops = S.Register.Height, BigHeists = S.Register.HeistHeight } do
		watch(workspace:WaitForChild(name, 30), function(shop)
			local reg = shop:WaitForChild("Register", 15)
			local shopId = shop:GetAttribute("ShopId") or (reg and reg:GetAttribute("ShopId")) or shop.Name
			if reg and reg:IsA("BasePart") and type(shopId) == "string" then
				buildRegister(shopId, reg, height)
			end
		end)
	end

	task.spawn(function()
		while true do
			local i = 1
			while i <= #updaters do
				local u = updaters[i]
				if u.Gui.Parent == nil then
					table.remove(updaters, i)
				else
					local ok, err = pcall(u.Update)
					if not ok then
						warn("[WorldSigns]", err)
					end
					i += 1
				end
			end
			task.wait(S.Tick)
		end
	end)
end

return WorldSigns
