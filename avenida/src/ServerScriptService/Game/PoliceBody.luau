--!strict
--[[
	PoliceBody (ModuleScript em ServerScriptService > Game): escolhe o corpo do policial. Se os modelos da tropa nova (Config.TroopLook) já estão no jogo, é o dela,
	na patente pedida (PoliceDress); se não (ID 0, ou não chegaram), devolve nil e quem chamou monta o de sempre (Config.PoliceLook): a rua nunca fica sem polícia.
	Usam o GuardBody (os que correm na rua) e o PedestrianBodies (os três da cena de abertura).
	  • PoliceBody.Find(id, rank, deadline?) -> { Look, Person, Index, Kit, Gear, Rank }?     o que o CraftedBody.Assemble precisa. deadline = até quando esperar um
	                                             modelo que tem ID e ainda está chegando
	  • PoliceBody.Finish(model, found)     pinta as peças da patente e põe o atributo Dress (a patente), que é como a tela sabe que ele é da tropa nova
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)
local PoliceDress = require(ReplicatedStorage.Shared.PoliceDress)
local CraftedBody = require(script.Parent.CraftedBody)

local PoliceBody = {}

export type Found = { Look: any, Person: any, Index: number, Kit: Instance, Gear: Instance, Rank: string }

local function labelsOf(gear: Instance): { string }
	local seen: { [string]: boolean }, out = {}, {}
	for _, d in gear:GetDescendants() do
		local label = if d:IsA("BasePart") then string.match(d.Name, "^(.-)_%x%x%x%x%x%x") else nil
		if label and not seen[label] then
			seen[label] = true
			table.insert(out, label)
		end
	end
	return out
end

function PoliceBody.Find(id: string, rank: string, deadline: number?): Found?
	local look = Config.TroopLook
	local person, index = PoliceDress.Person(Config, id)
	if not (look.On and person and index) then
		return nil
	end
	local gear = CraftedBody.Find(person.Model, deadline)
	local kit = if gear then CraftedBody.Find(look.Body, deadline) else nil
	if not (gear and kit) then
		return nil
	end
	return { Look = look, Person = PoliceDress.Wearing(look, person, rank, labelsOf(gear)), Index = index, Kit = kit, Gear = gear, Rank = rank }
end

function PoliceBody.Finish(model: Model, found: Found)
	local wear = model:FindFirstChild("Wear")
	for _, p in if wear then wear:GetChildren() else {} do
		local color = if p:IsA("BasePart") then PoliceDress.Paint(found.Look, found.Person, found.Rank, p.Name, p.Color:ToHex()) else nil
		if color then
			(p :: BasePart).Color = Color3.fromRGB(color[1], color[2], color[3])
		end
	end
	model:SetAttribute("Dress", found.Rank)
end

return PoliceBody
