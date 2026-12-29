--[[
	SpeedSigns (ModuleScript em StarterPlayer > StarterPlayerScripts): a cor da placa de VELOCIDADE MÍNIMA de cada porta (Workspace.SpeedSpots, builder/cartao.py;
	contas no Shared/SpeedGate). O número já vem escrito do mapa; aqui o aro fica verde para quem já corre o que o lugar pede e vermelho para quem não corre.
	Quando a pessoa passa do que uma zona pede, um aviso curto conta que ela abriu.
	  SpeedSigns.Update(state)   o State chegou
	  SpeedSigns.Start()         uma vez
]]

local Workspace = game:GetService("Workspace")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared:WaitForChild("Config"))
local Locale = require(Shared:WaitForChild("Locale"))
local SpeedGate = require(Shared:WaitForChild("SpeedGate"))

local PanelKit = require(script.Parent:WaitForChild("PanelKit"))

local SpeedSigns = {}

local G = Config.SpeedGate
local rims: { [BasePart]: string } = {} -- cada aro e o lugar dele
local kmh: number? = nil

local function paint(rim: BasePart, id: string)
	if kmh then
		local c = if SpeedGate.May(id, kmh) then G.Open else G.Shut
		rim.Color = Color3.fromRGB(c[1], c[2], c[3])
	end
end

-- o modelo do Blender pode chegar depois do mapa, e os gráficos leves tiram e devolvem o de longe
local function consider(spot: Instance, part: Instance)
	if part:IsA("BasePart") and string.sub(part.Name, 1, 4) == "Aro_" then
		rims[part] = spot.Name
		paint(part, spot.Name)
		part.Destroying:Once(function()
			rims[part] = nil
		end)
	end
end

function SpeedSigns.Update(state: any)
	if type(state) ~= "table" then
		return
	end
	local before, now = kmh, SpeedGate.Kmh(state)
	if now == before then
		return
	end
	kmh = now
	for rim, id in rims do
		paint(rim, id)
	end
	if before == nil or now < before then
		return -- (o primeiro State, e quem renasceu: nada se abriu agora)
	end
	for zone = Config.Map.ActiveZones, 1, -1 do -- treinou muito de uma vez: só a mais longe
		local need = SpeedGate.Min(zone)
		if need > before and need <= now then
			PanelKit.Toast("SPEED_OPEN", "good", { need = need, zone = Locale.T("PHONE_ZONE_" .. zone) })
			return
		end
	end
end

function SpeedSigns.Start()
	local folder = Workspace:WaitForChild("SpeedSpots", 20)
	if not folder then
		return -- mapa sem as placas: o botão e o aviso continuam dizendo quanto falta
	end
	for _, spot in folder:GetChildren() do
		for _, part in spot:GetDescendants() do
			consider(spot, part)
		end
		spot.DescendantAdded:Connect(function(part)
			consider(spot, part)
		end)
	end
end

return SpeedSigns
