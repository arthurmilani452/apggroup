--[[
	HeadTop: a altura do que a pessoa tem na cabeça (cabelo, gorro, chapéu, a fantasia da loja), a partir do meio dela. Dela saem o lugar da coroinha
	(CrownFX) e o do nome com o cargo (NameTag, NameLift): o nome nunca entra na cabeça.
	  HeadTop.Reach(quadro, peça) -> número             até onde a peça sobe, vista da cabeça (a peça pode estar torta)
	  HeadTop.Of(corpo, cabeça, até) -> número          o topo de tudo; no máximo `até` studs acima da cabeça pelada
	Asa, brinco, mochila e o que mais fica do lado ou atrás não contam.
]]

local HeadTop = {}

function HeadTop.Reach(frame: CFrame, part: BasePart): number
	local at, size = frame:ToObjectSpace(part.CFrame), part.Size
	return at.Position.Y + (math.abs(at.RightVector.Y) * size.X + math.abs(at.UpVector.Y) * size.Y + math.abs(at.LookVector.Y) * size.Z) / 2
end

function HeadTop.Of(character: Instance, head: BasePart, tall: number): number
	local bare = head.Size.Y / 2
	local top = bare
	local function count(part: Instance?)
		if part and part:IsA("BasePart") and part.Transparency < 0.9 then
			local at = head.CFrame:PointToObjectSpace(part.CFrame.Position)
			if math.abs(at.X) < head.Size.X * 0.45 and math.abs(at.Z) < head.Size.Z * 0.75 and at.Y > -0.35 * head.Size.Y then
				top = math.max(top, HeadTop.Reach(head.CFrame, part))
			end
		end
	end
	for _, thing in character:GetChildren() do
		if thing:IsA("Accessory") then
			count(thing:FindFirstChild("Handle"))
		elseif thing:IsA("Folder") then -- a fantasia (Shared/Costume)
			for _, part in thing:GetChildren() do
				count(part)
			end
		end
	end
	return math.min(top, bare + tall)
end

return HeadTop
