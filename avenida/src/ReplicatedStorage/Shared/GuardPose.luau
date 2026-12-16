--[[
	GuardPose: qual animação o segurança toca (Task 23). Puro (sem serviços do Roblox; testado no Lune).
	Pela velocidade no chão, como o Animate R15 do Roblox: parado (Idle), andando (Walk) ou correndo (Run), com a
	velocidade da animação acompanhando a do corpo para o passo casar com o chão. Tonto não toca nada (as estrelas
	do efeito Dizzy mostram). Com a pose de agora (current), troca só depois de passar do limite por Hysteresis
	(studs/s): a velocidade oscilando em volta de um limite não fica piscando entre duas animações.
]]

local GuardPose = {}

export type Settings = {
	MoveAbove: number,
	RunAbove: number,
	WalkRef: number,
	RunRef: number,
	MinRate: number,
	MaxRate: number,
	Hysteresis: number?,
}

-- cfg = Config.Animations.Guard; speed = velocidade no chão (studs/s); current = pose tocando agora (opcional)
-- devolve a pose ("Idle", "Walk", "Run" ou nil = nenhuma) e a velocidade da animação (1 = normal)
function GuardPose.Pick(cfg: Settings, speed: number, knocked: boolean, current: string?): (string?, number)
	if knocked then
		return nil, 1
	end
	local band = cfg.Hysteresis or 0
	-- andando ou correndo: só para abaixo de MoveAbove - band; parado: só anda acima de MoveAbove + band
	local moveAbove = cfg.MoveAbove + (if current == "Walk" or current == "Run" then -band elseif current == "Idle" then band else 0)
	-- correndo: só volta a andar abaixo de RunAbove - band; andando: só corre acima de RunAbove + band
	local runAbove = cfg.RunAbove + (if current == "Run" then -band elseif current == "Walk" then band else 0)
	if speed ~= speed or speed < moveAbove then -- NaN conta como parado
		return "Idle", 1
	end
	if speed < runAbove then
		return "Walk", math.clamp(speed / cfg.WalkRef, cfg.MinRate, cfg.MaxRate)
	end
	return "Run", math.clamp(speed / cfg.RunRef, cfg.MinRate, cfg.MaxRate)
end

return GuardPose
