--[[
	GuardPose: qual animação o segurança toca (Task 23). Puro (sem serviços do Roblox; testado no Lune).
	Pela velocidade no chão, como o Animate R15 do Roblox: parado (Idle), andando (Walk) ou correndo (Run), com a
	velocidade da animação acompanhando a do corpo para o passo casar com o chão. Tonto não toca nada (as estrelas
	do efeito Dizzy mostram).
]]

local GuardPose = {}

export type Settings = {
	MoveAbove: number,
	RunAbove: number,
	WalkRef: number,
	RunRef: number,
	MinRate: number,
	MaxRate: number,
}

-- cfg = Config.Animations.Guard; speed = velocidade no chão (studs/s)
-- devolve a pose ("Idle", "Walk", "Run" ou nil = nenhuma) e a velocidade da animação (1 = normal)
function GuardPose.Pick(cfg: Settings, speed: number, knocked: boolean): (string?, number)
	if knocked then
		return nil, 1
	end
	if speed ~= speed or speed < cfg.MoveAbove then -- NaN conta como parado
		return "Idle", 1
	end
	if speed < cfg.RunAbove then
		return "Walk", math.clamp(speed / cfg.WalkRef, cfg.MinRate, cfg.MaxRate)
	end
	return "Run", math.clamp(speed / cfg.RunRef, cfg.MinRate, cfg.MaxRate)
end

return GuardPose
