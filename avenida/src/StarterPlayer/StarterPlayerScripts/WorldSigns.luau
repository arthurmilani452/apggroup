--[[
	WorldSigns (ModuleScript em StarterPlayer > StarterPlayerScripts)
	Placas no mundo (BillboardGui só na tela do jogador, AlwaysOnTop desligado):
	  • terreno: o nome do dono (dourado para quem tem o VIP) em cima da casa, no attachment Sign. O tamanho é em studs: de longe ele encolhe junto
	    com a base. Só de perto aparecem o cofre e "protegida 2:31" / "escudo de novato", embaixo do nome, e "terreno livre" no que está vazio
	  • arco da zona: nome, perigo em estrelas e arma recomendada, no attachment SignPoint
	  • caixa da loja e pedestal do golpe grande (o museu): "Reabre em 0:42", só para você (pelo Cooldowns do State)
	  • placas do builder (SurfaceGui no mundo): todo TextLabel com o atributo TextKey ganha o texto no idioma do
	    jogador (Locale.T); sem a chave nos Strings fica o texto que o builder escreveu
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

	-- um texto solto no mundo, sem caixa, com o tamanho em studs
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
		setText(ownerLabel, if owned and type(name) == "string" and name ~= "" then name else UI.upper(Locale.T("SIGN_FREE")))
		local owner = if owned then Players:GetPlayerByUserId(plot:GetAttribute("Owner")) else nil
		local vip = owner ~= nil and owner:GetAttribute("Vip") == true
		ownerLabel.TextColor3 = if vip then VIP_GOLD elseif owned then C.White else C.TextSoft
		ownerGui.MaxDistance = if owned then P.Far else P.Near
		detailGui.Enabled = owned
		-- o contorno é em pixels e não encolhe sozinho: fica na proporção da letra, para o nome não virar um borrão de longe
		local camera = workspace.CurrentCamera
		local far = if camera then math.max(1, (camera.CFrame.Position - sign.WorldPosition).Magnitude) else P.Far
		for _, label in { ownerLabel, vaultLabel, shieldLabel } do
			(label:FindFirstChildOfClass("UIStroke") :: UIStroke).Thickness = math.clamp(P.Stroke / far, 0.5, 4)
		end
		if not owned then
			return
		end
		setText(vaultLabel, UI.upper(Locale.T("SIGN_VAULT", { amount = Format.Short(tonumber(plot:GetAttribute("Vault")) or 0) })))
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
-- Arcos das zonas
---------------------------------------------------------------------
local function recommendedWeapon(zone: number): string?
	local best: string? = nil
	for _, def in Config.Shops do
		if def.Zone == zone and def.Enabled and def.Weapon then
			best = def.Weapon
			break
		end
	end
	return best
end

local function buildZone(arch: Model)
	local zone = arch:GetAttribute("Zone")
	local point = arch:FindFirstChild("SignPoint", true)
	if not point then
		local signPart = arch:WaitForChild("Sign", 15) -- o SignPoint é filho da peça Sign
		point = signPart and signPart:WaitForChild("SignPoint", 15)
	end
	if type(zone) ~= "number" or not (point and point:IsA("Attachment")) or not point.Parent then
		return
	end
	if point.Parent:FindFirstChild("ZoneInfoSign") then
		return
	end
	local z = S.Zone
	local gui, card = board(point, "ZoneInfoSign", z.W, z.H, S.ZoneMax, 0.5, Vector3.new(0, z.Offset, 0))
	UI.label({
		Size = UDim2.new(1, -20, 0, 36),
		Position = UDim2.fromOffset(10, 6),
		Text = Locale.T("ZONE_" .. zone),
		Parent = card,
	})
	local stars = math.clamp(zone, 0, Config.Stars.Max)
	UI.label({
		Size = UDim2.new(1, -20, 0, 26),
		Position = UDim2.fromOffset(10, 44),
		-- estrelas cheias e apagadas como no Ferro-Velho (★ dourada / ★ cinza)
		Text = string.format(
			'%s <font color="#%s">%s</font><font color="#%s">%s</font>',
			Locale.T("SIGN_DANGER"),
			C.Gold:ToHex(),
			string.rep("★", stars),
			C.Gray:ToHex(),
			string.rep("★", Config.Stars.Max - stars)
		),
		RichText = true,
		TextColor3 = C.Orange,
		StrokeThickness = 1.5,
		Parent = card,
	})
	local weapon = recommendedWeapon(zone)
	if weapon then
		UI.label({
			Size = UDim2.new(1, -20, 0, 26),
			Position = UDim2.fromOffset(10, 72),
			Text = Locale.T("SIGN_WEAPON", { weapon = Locale.T("WEAPON_" .. weapon) }),
			TextColor3 = C.TextSoft,
			StrokeThickness = 1.5,
			Parent = card,
		})
	end
	gui.Parent = point.Parent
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
-- 18,4 / 18.4 (vírgula no português); inteiro sem casa decimal
local function decimal(n: number): string
	if n % 1 == 0 then
		return string.format("%d", n)
	end
	return Format.Number(n, 1, "", if Locale.Language() == "pt" then "," else ".")
end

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
		setText(title :: TextLabel, Locale.T("TREADMILL_TITLE", { name = Locale.T("TREAD_NAME_" .. TreadmillLook.Stage(level)), level = level }))
		local value = decimal(TreadmillRules.Speed(level))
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

local function localizeWorld()
	for _, obj in workspace:GetDescendants() do
		local ok, err = pcall(localizeLabel, obj)
		if not ok then
			warn("[WorldSigns] TextKey:", err)
		end
		treadmillScreen(obj)
	end
	workspace.DescendantAdded:Connect(function(obj)
		local ok, err = pcall(localizeLabel, obj)
		if not ok then
			warn("[WorldSigns] TextKey:", err)
		end
		treadmillScreen(obj)
	end)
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
	local map = workspace:WaitForChild("Map", 30)
	watch(map, function(child)
		if child:IsA("Model") and string.sub(child.Name, 1, 8) == "ZoneArch" then
			buildZone(child)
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
