-- Regras do botão de opinião. Puro: sem serviços do Roblox (o servidor e o spec usam o mesmo código).
local Config = require(script.Parent.Config)

local FeedbackRules = {}

-- O texto é do jogador e o time lê num terminal (tools/feedback/ler.py): tira os caracteres de controle (ESC, BEL, o CSI de 8
-- bits e os outros de U+0000 a U+001F, U+007F e U+0080 a U+009F), que mexeriam no terminal de quem lê, menos a quebra de linha;
-- o tab vira espaço. Depois tira os espaços e quebras de linha das pontas. Qualquer coisa que não seja texto vira ""
function FeedbackRules.Clean(text: any): string
	if type(text) ~= "string" then
		return ""
	end
	local s = string.gsub(text, "\t", " ")
	s = string.gsub(s, "[\0-\8\11-\31\127]", "")
	s = string.gsub(s, "\194[\128-\159]", "")
	return (string.gsub(string.gsub(s, "^%s+", ""), "%s+$", ""))
end

-- devolve (ok, motivo). Motivos são chaves de texto (Strings): FEEDBACK_STARS, FEEDBACK_TEXT
function FeedbackRules.Validate(stars: any, text: any): (boolean, string?)
	if type(stars) ~= "number" or stars ~= stars or stars < 1 or stars > 5 or stars % 1 ~= 0 then
		return false, "FEEDBACK_STARS"
	end
	if type(text) ~= "string" then
		return false, "FEEDBACK_TEXT"
	end
	-- teto em bytes ANTES de aparar: o gsub de espaços é quadrático num texto enorme de espaços (4 bytes por letra no máximo)
	if #text > Config.Feedback.MaxChars * 4 + 64 then
		return false, "FEEDBACK_TEXT"
	end
	local letters = utf8.len(FeedbackRules.Clean(text))
	if letters == nil or letters > Config.Feedback.MaxChars then -- nil: bytes que não são texto UTF-8
		return false, "FEEDBACK_TEXT"
	end
	return true, nil
end

-- uma opinião a cada Config.Feedback.Interval segundos por jogador (lastSentAt = nil: nunca mandou)
function FeedbackRules.CanSend(lastSentAt: number?, now: number): boolean
	return lastSentAt == nil or now - lastSentAt >= Config.Feedback.Interval
end

function FeedbackRules.Key(now: number, userId: number): string
	return string.format("%d_%d", now, userId)
end

return FeedbackRules
