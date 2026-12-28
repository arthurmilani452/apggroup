--[[
	RidePic (ModuleScript em StarterPlayer > StarterPlayerScripts): o retrato de um veículo da corrida (Config.Rides), para o cartão das taças (RideScene),
	a garagem (RidePanel) e o botão dele (EscapeBar). A figurinha desenhada (art/icones_veiculos.py: AssetIds.veic_<id>, e a sombra dela, veic_<id>_sombra);
	enquanto ela não tem ID, o próprio modelo parado num quadro 3D, na mesma pose.
	  RidePic.New(parent, id, props) -> retrato
	      retrato.Object        o quadro (quem pediu diz o Size, o Position e o ZIndex dele nas props)
	      retrato.Set(id, how?) troca o veículo; how: nil = aceso, "shade" = só a sombra (o que ainda é surpresa), "off" = apagado (agora não dá)
	O "Skate" também vale: é a figurinha de sempre dele.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local AssetIds = require(Shared:WaitForChild("AssetIds")) :: { [string]: string }
local RideModel = require(Shared:WaitForChild("RideModel"))
local UI = require(script.Parent:WaitForChild("UIKit"))

local RidePic = {}

export type Pic = { Object: Frame, Set: (id: string, how: string?) -> () }

local WHITE, DIM = Color3.new(1, 1, 1), Color3.fromRGB(150, 158, 184)
local NIGHT = Color3.fromRGB(16, 20, 44) -- a cor da sombra
local LENS = 24
-- de onde a figurinha olha cada um (a frente dele é o -Z e fica para a direita de quem olha): a mesma conta do art/icones_veiculos.py
local EYES: { [string]: Vector3 } = {
	Bicicleta = Vector3.new(1.35, 0.42, -0.8), Patinete = Vector3.new(1.3, 0.42, -0.95), Rolima = Vector3.new(1.05, 0.72, -1.05),
	Hoverboard = Vector3.new(1, 0.95, -0.95), Carrinho = Vector3.new(1.15, 0.5, -1), Capivara = Vector3.new(1, 0.34, -1.2),
}

local function image(name: string): string?
	local id = AssetIds[name]
	return if type(id) == "string" and id ~= "" then id else nil
end

-- o modelo inteiro cabendo no quadro, visto do mesmo lado da figurinha
local function shoot(view: ViewportFrame, id: string)
	local puppet = RideModel.Puppet(id, view)
	local middle, radius = puppet.Middle, puppet.Size.Magnitude / 2
	local eye = EYES[id] or EYES.Bicicleta
	puppet.Place(CFrame.new(-middle))
	local camera = Instance.new("Camera")
	camera.FieldOfView = LENS
	camera.CFrame = CFrame.lookAt(eye.Unit * math.max(1, radius) * 0.92 / math.tan(math.rad(LENS / 2)), Vector3.zero)
	camera.Parent = view
	view.CurrentCamera = camera
end

function RidePic.New(parent: Instance, id: string, props: { [string]: any }): Pic
	props.Name, props.BackgroundTransparency, props.Parent = props.Name or "Pic", 1, parent
	local frame = UI.create("Frame", props)
	local flat: ImageLabel? = nil
	local views: { [string]: ViewportFrame } = {}
	local pic = { Object = frame } :: any
	function pic.Set(now: string, how: string?)
		local name = if now == "Skate" then "skate" else "veic_" .. string.lower(now)
		local shade = how == "shade"
		local drawn = (if shade then image(name .. "_sombra") else nil) or image(name)
		local tint = if how == "off" then DIM else WHITE
		for one, view in views do
			view.Visible = drawn == nil and one == now
		end
		if drawn then
			local label: ImageLabel = flat or UI.create("ImageLabel", { Name = "Image", Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, ScaleType = Enum.ScaleType.Fit, ZIndex = props.ZIndex or 1, Parent = frame })
			flat = label
			label.Visible, label.Image = true, drawn
			label.ImageColor3 = if shade and not image(name .. "_sombra") then NIGHT else tint
			label.ImageTransparency = if how == "off" then 0.35 else 0
			return
		elseif flat then
			flat.Visible = false
		end
		local view = views[now]
		if not view then
			view = UI.create("ViewportFrame", { Name = now, Size = UDim2.fromScale(1, 1), BackgroundTransparency = 1, LightDirection = Vector3.new(0.5, -1, 0.7), ZIndex = props.ZIndex or 1, Parent = frame })
			views[now] = view
			shoot(view, now)
		end
		view.Ambient, view.LightColor = if shade then Color3.new() else Color3.fromRGB(168, 168, 184), if shade then Color3.new() else Color3.fromRGB(255, 246, 226)
		view.ImageColor3, view.ImageTransparency = tint, if how == "off" then 0.35 else 0
	end
	pic.Set(id)
	return pic
end

return RidePic
