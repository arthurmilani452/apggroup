--[[
	Format (ModuleScript em ReplicatedStorage > Shared)          dono: foundation
	Números e tempos em texto. PURO (sem API do Roblox): dá para testar no Lune.
	Quem quer o formato do idioma do jogador usa Locale.Number / Locale.Money (que chamam este módulo
	com o separador certo: pt "1.234", en "1,234").

	API:
	  Format.Number(n, decimals?, thousandsSep?, decimalSep?) -> "1,234" / "1.234,5"
	                                   de um bilhão em diante o número inteiro não cabe em lugar nenhum: sai o do Short ("$1.24B")
	  Format.Int(n, thousandsSep?)  -> inteiro com separador de milhar (arredonda para baixo)
	  Format.Short(n)               -> "1.5K", "2.3M" (placas e placares com pouco espaço)
	  Format.Digits(n, thousandsSep?) -> até um milhão, inteiro ("98.320"); daí em diante, curto ("1.2M"): a velocidade nas telas
	  Format.Time(seconds)          -> "4:05" (minutos:segundos, para contagens)
	  Format.Clock(minutesOfDay)    -> "05:00" (relógio do turno; mesmo formato em pt e en)
	  Format.Percent(p)             -> "88%" (p de 0 a 100)
]]

local Format = {}

local FULL = 1e9

function Format.Number(n: number, decimals: number?, thousandsSep: string?, decimalSep: string?): string
	if n ~= n or n == math.huge or n == -math.huge then
		return "0"
	end
	local places = decimals or 0
	if places == 0 and math.abs(n) >= FULL then
		return Format.Short(n)
	end
	local negative = n < 0
	n = math.abs(n)
	local scale = 10 ^ places
	local scaled = math.floor(n * scale + 0.5)
	local intPart = math.floor(scaled / scale)
	local fracPart = scaled - intPart * scale
	local digits = string.format("%.0f", intPart) -- %d não aguenta mais que 9 quintilhões
	local sep = thousandsSep or ","
	local out = digits
	if sep ~= "" and #digits > 3 then
		local first = #digits % 3
		local pieces = {}
		if first > 0 then
			table.insert(pieces, string.sub(digits, 1, first))
		end
		for i = first + 1, #digits, 3 do
			table.insert(pieces, string.sub(digits, i, i + 2))
		end
		out = table.concat(pieces, sep)
	end
	if places > 0 then
		out ..= (decimalSep or ".") .. string.format("%0" .. places .. "d", fracPart)
	end
	if negative and scaled > 0 then
		out = "-" .. out
	end
	return out
end

function Format.Int(n: number, thousandsSep: string?): string
	if n ~= n then
		return "0"
	end
	local whole = if n >= 0 then math.floor(n) else -math.floor(-n)
	return Format.Number(whole, 0, thousandsSep)
end

-- mil, milhão, bilhão, trilhão, quadrilhão, quintilhão, sextilhão, septilhão: os de sempre dos jogos do Roblox
local SUFFIXES = { "", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp" }
Format.Suffixes = SUFFIXES

function Format.Short(n: number): string
	if n ~= n then
		return "0"
	end
	local negative = n < 0
	n = math.floor(math.abs(n))
	local text
	if n < 1000 then
		text = string.format("%d", n)
	else
		local index = 1
		local value = n
		while value >= 1000 * (1 - 1e-12) and index < #SUFFIXES do
			value /= 1000
			index += 1
		end
		if value >= 100 then
			text = string.format("%d", math.floor(value + 1e-9))
		elseif value >= 10 then
			text = string.format("%.1f", math.floor(value * 10 + 1e-6) / 10)
		else
			text = string.format("%.2f", math.floor(value * 100 + 1e-6) / 100)
		end
		if string.find(text, ".", 1, true) then
			text = string.gsub(text, "0+$", "")
			text = string.gsub(text, "%.$", "")
		end
		text ..= SUFFIXES[index]
	end
	return (if negative then "-" else "") .. text
end

function Format.Digits(n: number, thousandsSep: string?): string
	return if math.abs(n) >= 1e6 then Format.Short(n) else Format.Int(n, thousandsSep)
end

function Format.Time(seconds: number): string
	seconds = math.max(0, math.floor(seconds))
	return string.format("%d:%02d", seconds // 60, seconds % 60)
end

function Format.Clock(minutesOfDay: number): string
	local total = math.floor(minutesOfDay) % 1440
	return string.format("%02d:%02d", total // 60, total % 60)
end

function Format.Percent(p: number): string
	if p ~= p then
		return "0%"
	end
	return string.format("%d%%", math.floor(p + 0.5))
end

return Format
