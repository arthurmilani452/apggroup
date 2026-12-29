--[[
	ArmPhoto (ModuleScript em StarterPlayer > StarterPlayerScripts): a foto de uma arma num ImageLabel: a loja, o cinto e o botão de atacar do celular.
	Quem tem desenho enviado (ShopView.WeaponIcons no AssetIds, ou a figurinha do visual raro) aparece nele. As que ainda não têm (as três de zoeira) aparecem no
	próprio modelo, já no minério do degrau, parado numa janelinha (ViewportFrame): quando o desenho chegar, ele entra sozinho no lugar.
	  ArmPhoto.Set(imagem, arma, degrau, visual raro?)   põe ou troca a foto
	  ArmPhoto.Want(arma, degrau, função)                os modelos dos degraus moram no servidor (ModelNames.ServerOnly): pede este, um pedido por vez, e chama a função quando
	                                                    ele chegar. Se já está aqui, ou se não existe, a função não é chamada
	  ArmPhoto.Shade(imagem, cor)                         a foto inteira dessa cor (a sombra de quem falta a Planta; branco = normal)
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local ArmRules = require(Shared:WaitForChild("ArmRules"))
local AssetIds = require(Shared:WaitForChild("AssetIds"))
local ShopView = require(Shared:WaitForChild("ShopView"))
local WeaponBuilder = require(Shared:WaitForChild("WeaponBuilder"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local ArmPhoto = {}

local FOV = 24
local POSE = CFrame.Angles(0, 0, math.rad(20)) * CFrame.Angles(math.rad(14), 0, 0) * CFrame.Angles(0, math.rad(-64), 0) -- de lado, com o cano para a direita e para cima

local function draw(icon: ImageLabel, id: string, star: number)
	local view = UI.create("ViewportFrame", {
		Name = "Photo", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, Ambient = Color3.fromRGB(184, 184, 200), LightColor = UI.Colors.Paper, LightDirection = Vector3.new(-0.4, -1, -0.8),
		ImageColor3 = icon.ImageColor3, ZIndex = icon.ZIndex, Parent = icon,
	})
	local camera = UI.create("Camera", { FieldOfView = FOV, Parent = view })
	view.CurrentCamera = camera
	local model = WeaponBuilder.Weapon(id, nil, star)
	model.PrimaryPart = nil
	model.WorldPivot = CFrame.new(model.WorldPivot.Position)
	model.Parent = view
	local center, size = model:GetBoundingBox()
	model:PivotTo(POSE * center:ToObjectSpace(model:GetPivot()))
	local wide = math.max(size.X * 0.44 + size.Z * 0.9, size.Y * 1.25)
	camera.CFrame = CFrame.new(0, 0, wide / 2 / math.tan(math.rad(FOV / 2)) + size.X / 2)
end

local TRIES, AGAIN = 6, 1 -- pediu depressa demais, ou a rede falhou: pede de novo, de tanto em tanto tempo (s)
local waiting: { [string]: { () -> () } } = {} -- quem espera cada modelo: a mesma arma está no cinto, no botão de atacar e na loja, e o pedido é um só
local told: { [string]: boolean } = {} -- os que o servidor já respondeu (mandou, ou não existem): não se pede de novo

function ArmPhoto.Want(id: string, star: number, done: () -> ())
	local name = WeaponBuilder.Name(id, star)
	local list = ReplicatedStorage:FindFirstChild("Models3D")
	if told[name] or (list and list:FindFirstChild(name)) then
		return
	elseif waiting[name] then
		table.insert(waiting[name], done)
		return
	end
	waiting[name] = { done }
	task.spawn(function()
		for _ = 1, TRIES do
			local called, ok = pcall(function()
				return ((ReplicatedStorage:WaitForChild("Remotes", 10) :: any):WaitForChild("Arms", 10) :: any):InvokeServer(id, star)
			end)
			if called and ok ~= nil then
				local line = waiting[name]
				waiting[name], told[name] = nil, true
				for _, one in if ok == true then line else {} do
					task.spawn(one)
				end
				return
			end
			task.wait(AGAIN)
		end
		waiting[name] = nil -- desistiu: quem precisar dele depois pede de novo
	end)
end

function ArmPhoto.Set(icon: any, id: string, star: number, look: string?)
	local picture = ArmRules.Picture(AssetIds, look, ShopView.WeaponIcons[id])
	local key = if picture ~= "" then "" else id .. star
	icon.Image = picture
	if (icon:GetAttribute("Photo") or "") == key then
		return
	end
	icon:SetAttribute("Photo", key)
	local old = icon:FindFirstChild("Photo")
	if old then
		old:Destroy()
	end
	if key ~= "" then
		draw(icon, id, star)
		ArmPhoto.Want(id, star, function()
			local plain = icon:FindFirstChild("Photo")
			if plain and icon:GetAttribute("Photo") == key then
				plain:Destroy()
				draw(icon, id, star)
			end
		end)
	end
end

function ArmPhoto.Shade(icon: any, color: Color3)
	icon.ImageColor3 = color
	local view = icon:FindFirstChild("Photo")
	if view then
		view.ImageColor3 = color
	end
end

return ArmPhoto
