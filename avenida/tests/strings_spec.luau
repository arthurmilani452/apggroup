return function(t)
	local Strings = t.require("ReplicatedStorage/Shared/Strings")
	for key in Strings.pt do t.check(Strings.en[key] ~= nil, "falta en." .. key) end
	for key in Strings.en do t.check(Strings.pt[key] ~= nil, "falta pt." .. key) end
	t.eq(Strings.pt.GAME_NAME, "ROUBE A AVENIDA", "nome pt")
	t.eq(Strings.en.GAME_NAME, "ROB THE AVENUE", "nome en")

	-- a trava do inglês: texto igual nos dois idiomas é tradução esquecida, a não ser que o motivo esteja aqui
	local same: { [string]: string } = {}
	for reason, keys in {
		["só número, sinal ou unidade"] = "MISSIONS_HOURS MISSIONS_MINUTES ROUTE_METERS DELIVERED_TOAST MINT_RATE MINT_SIGN_GAIN MINT_NEED_Delivered NEXT_TREASURE TREASURE_TAG TREAD_AFTER TREAD_UP "
			.. "TREADMILL_SPEED TREADMILL_LEVEL_UP BASE_NEXT_Income BASE_NEXT_Stamina SHOP_STAMP_STAR HUD_KMH COFRAO_CREW COFRAO_LEFT MALA_FIND_CHANCE REVENGE_TAG GANG_BOARD_VALUE ESCAPE_COUNT",
		["a primeira letra é a mesma"] = "HUD_ICON_Wallet HUD_ICON_Base HUD_ICON_Comum HUD_ICON_Raro HUD_ICON_Epico HUD_ICON_Parts SHOP_ICON_Parts BASE_ICON_Farm",
		["a mesma palavra no MENU"] = "MENU_TITLE MENU_Base",
		["nome próprio"] = "DOG_1 ITEM_Coxinha MARK_STYLE_Coxinha MALA_BENCH MALA_SIGN_NAME SHOP_Arcade SIGN_Arcade GUARD_VEST_FBI REBIRTH_ITEM_Robux",
		["a mesma palavra nas duas línguas"] = "MUG_CRIME TREAD_PLAY_LASER NEON_HOTEL NEON_CINEMA HUD_BASE CAM_REC CAM_NAME SHELF_TAB_4 REBIRTH_ITEM_Ranking TAB_DECODERS HUD_TURBO "
			.. "STORE_Vip STORE_Skate STORE_Turbo STYLE_Neon PHONE_ZONE_4",
		-- as esteiras TURBO, NEON DJ, MECHA, SAMURAI e LAVA
		["o tema da esteira se escreve igual nas duas línguas"] = "TREAD_NAME_3 TREAD_NAME_5 TREAD_NAME_10 TREAD_NAME_11 TREAD_NAME_13",
	} do
		for key in string.gmatch(keys, "%S+") do
			t.check(Strings.pt[key] ~= nil and Strings.pt[key] == Strings.en[key], key .. ": saiu da lista das iguais (" .. reason .. ")? Tire daqui")
			same[key] = reason
		end
	end
	local function blanks(text: string): string
		local names = {}
		for name in string.gmatch(text, "{%w+}") do
			if not table.find(names, name) then
				table.insert(names, name)
			end
		end
		table.sort(names)
		return table.concat(names, " ")
	end
	for key, text in Strings.pt do
		local english = Strings.en[key] or ""
		t.check(text ~= english or same[key] ~= nil, key .. ": está igual nos dois idiomas (" .. text .. "). Traduza, ou ponha na lista com o motivo")
		t.eq(blanks(english), blanks(text), key .. ": os espaços {assim} são os mesmos nos dois idiomas")
	end

	-- o nome da coisa roubada cabe na figurinha do álbum com letra de 12 no celular (com 22 letras ela dava 10)
	for _, lang in { "pt", "en" } do
		for key, text in Strings[lang] do
			t.check(not string.match(key, "^ITEM_") or (utf8.len(text) :: number) <= 19, lang .. "." .. key .. ": comprido demais para a figurinha (" .. text .. ")")
		end
	end

	-- o texto só manda a pessoa para um botão que existe, pelo nome escrito nele. O celular do canto virou o MENU: ele só aparece como coisa que se rouba
	for lang, word in { pt = "celular", en = "phone" } do
		for key, text in Strings[lang] do
			local thing = string.match(key, "^ITEM_") or string.match(key, "^CRIME_") or string.match(key, "^SHELF_DECO_")
			t.check(thing ~= nil or not string.find(string.lower(text), word, 1, true), lang .. "." .. key .. ": não há celular na tela, o botão é o MENU (" .. text .. ")")
		end
		local ready = Strings[lang].GANG_READY
		t.check(string.find(ready, Strings[lang].MENU_TITLE, 1, true) and string.find(ready, Strings[lang].MENU_Gang, 1, true), lang .. ".GANG_READY: diz os dois botões, como estão escritos")
		t.check(string.find(Strings[lang].GANG_BOARD_EMPTY, Strings[lang].MENU_TITLE, 1, true), lang .. ".GANG_BOARD_EMPTY: diz onde é")
	end
end
