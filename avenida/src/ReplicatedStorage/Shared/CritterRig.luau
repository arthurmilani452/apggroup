--!strict
--[[
	CritterRig (ModuleScript em ReplicatedStorage > Shared): o esqueleto dos bichos com juntas (Config.CritterLook), igual para as telas que mexem neles: a
	Critters (pombo, caranguejo, cão e gato) e a WorldLife (gaivota, peixe e golfinho). Só contas, sem criar tabela por quadro: quem copia o modelo e move as
	peças é a tela, e quem diz a pose é o CritterMoves (que escreve em rig.pose).
	  • CritterRig.New(look, by?)       -> o esqueleto parado; by = quantas vezes o bicho foi esticado em cada eixo (o pombo gordo, o tamanho da gaivota)
	  • CritterRig.Joint(rig, peça)     -> o número da junta de uma peça, pelo começo do nome dela ("AsaE_A7B6CB"); 0 = vai com o bicho inteiro
	  • CritterRig.Near(rig, j, lugar)  -> o lugar da peça em relação à junta j, a partir de onde ela fica em relação ao pivô do bicho
	  • CritterRig.Solve(rig, cf)       -> com o bicho em cf, onde está cada junta na pose de agora (em rig.frames); a peça fica em rig.frames[j] * o lugar dela
]]

local CritterRig = {}

-- o nome de cada junta, o pai (0 = o bicho inteiro), o ponto dela, o pulo do ponto do pai até o dela, a pose e onde ela está
export type Rig = { names: { string }, parent: { number }, at: { Vector3 }, hop: { CFrame }, pose: { [string]: CFrame }, frames: { CFrame } }

function CritterRig.New(look: any, by: Vector3?): Rig
	local wide = by or Vector3.new(1, 1, 1)
	local rig: Rig = { names = {}, parent = {}, at = {}, hop = {}, pose = {}, frames = {} }
	for j, spec in look.Joints do
		local at = Vector3.new(spec.At[1], spec.At[2], spec.At[3])
		-- o pé (Pe...) do gordo só se afasta: a perna continua do mesmo tamanho
		at *= if string.sub(spec.Label, 1, 2) == "Pe" then Vector3.new(wide.X, 1, wide.Z) else wide
		local up = if spec.Parent then table.find(rig.names, spec.Parent) or 0 else 0
		rig.names[j], rig.parent[j], rig.at[j] = spec.Label, up, at
		rig.hop[j] = CFrame.new(if up == 0 then at else at - rig.at[up])
		rig.pose[spec.Label], rig.frames[j] = CFrame.new(), CFrame.new()
	end
	return rig
end

function CritterRig.Joint(rig: Rig, part: string): number
	return table.find(rig.names, string.match(part, "^([^_]+)_") or part) or 0
end

function CritterRig.Near(rig: Rig, joint: number, place: CFrame): CFrame
	return if joint == 0 then place else CFrame.new(-rig.at[joint]) * place
end

function CritterRig.Solve(rig: Rig, cf: CFrame)
	local frames, pose = rig.frames, rig.pose
	for j, name in rig.names do
		local up = rig.parent[j]
		frames[j] = (if up == 0 then cf else frames[up]) * rig.hop[j] * pose[name]
	end
end

return CritterRig
