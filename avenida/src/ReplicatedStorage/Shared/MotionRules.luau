-- Decisões de movimento e de repetição sem depender de serviços do cliente.
local MotionRules = {}

function MotionRules.Reduced(preference: boolean?, system: boolean): boolean
	return if preference == nil then system else preference
end

function MotionRules.Allowed(now: number, previous: number?, gap: number): boolean
	return previous == nil or now >= previous + gap
end

function MotionRules.PressSound(busy: boolean, disabled: boolean, sound: string?): string?
	if busy then
		return nil
	end
	return if disabled then "UiDeny" else sound or "UiPress"
end

return MotionRules
