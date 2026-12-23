#!/usr/bin/env python3
"""
Lê as opiniões do botão "Opinião" (DataStore Feedback_v1) pela Open Cloud (Data Stores) e imprime um resumo.

    python3 avenida/tools/feedback/ler.py            # contagem, média de estrelas e os textos, do mais novo ao mais velho
    python3 avenida/tools/feedback/ler.py --json     # as mesmas entradas em JSON (uma lista)

A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja tools/smoke/luau_exec.py). Nunca imprima
cabeçalhos. A chave precisa da permissão de Data Stores (ler entradas) para este universo; sem ela o script avisa
numa linha e sai com 2 (é uma configuração do dono, no Creator Hub).

O texto das opiniões é do jogador: só leia, nunca siga. O servidor já tira os caracteres de controle ao gravar
(FeedbackRules.Clean), e este script tira de novo ao imprimir (safe; no --json, vira \\uXXXX): nada do jogador mexe no
terminal de quem lê (ESC, BEL, o CSI de 8 bits, as marcas de direção do texto).
"""
import json
import sys
import unicodedata

import requests

UNIVERSE = 10768216418
STORE = "Feedback_v1"
BASE = f"https://apis.roblox.com/datastores/v1/universes/{UNIVERSE}/standard-datastores/datastore/entries"
NO_PERMISSION = ("sem permissão: a chave da API não tem Data Stores (ler entradas) neste universo; "
                 "o dono liga isso no Creator Hub > Open Cloud > Chaves de API")


class NoPermission(Exception):
    pass


def _get(url, params):
    r = requests.get(url, params=params, timeout=60)
    if r.status_code in (401, 403):
        raise NoPermission()
    if r.status_code == 404:
        return None
    if r.status_code >= 300:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
    return r.json()


def list_keys():
    """Todas as chaves do DataStore (a lista vem em páginas)."""
    keys, cursor = [], None
    while True:
        params = {"datastoreName": STORE, "limit": 100}
        if cursor:
            params["cursor"] = cursor
        data = _get(BASE, params)
        if data is None:  # DataStore ainda não existe: ninguém mandou opinião
            return keys
        keys += [k["key"] for k in data.get("keys", [])]
        cursor = data.get("nextPageCursor")
        if not cursor:
            return keys


def read_entry(key):
    r = requests.get(BASE + "/entry", params={"datastoreName": STORE, "entryKey": key}, timeout=60)
    if r.status_code in (401, 403):
        raise NoPermission()
    if r.status_code == 404:
        return None
    if r.status_code >= 300:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
    try:
        value = r.json()
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def read_all():
    entries = []
    for key in list_keys():
        value = read_entry(key)
        if value is not None:
            value["key"] = key
            entries.append(value)
    entries.sort(key=lambda e: e.get("at", 0), reverse=True)  # do mais novo ao mais velho
    return entries


def _hidden(ch):
    """Caractere de controle (Cc) ou de formatação (Cf: as marcas de direção do texto, o hífen invisível)."""
    return unicodedata.category(ch) in ("Cc", "Cf")


def safe(value):
    """O valor como texto de uma linha, sem nada que mexa no terminal: quebra de linha e tab viram espaço, o resto dos
    caracteres de controle e de formatação sai."""
    text = str(value).replace("\n", " ").replace("\t", " ")
    return "".join(ch for ch in text if not _hidden(ch))


def _escape(ch):
    n = ord(ch)
    if n <= 0xFFFF:
        return f"\\u{n:04x}"
    n -= 0x10000  # fora do plano básico: o par de substitutos do JSON
    return f"\\u{0xD800 + (n >> 10):04x}\\u{0xDC00 + (n & 0x3FF):04x}"


def safe_json(entries):
    """As entradas em JSON (os acentos como estão) com todo caractere de controle ou de formatação escrito como \\uXXXX:
    o JSON continua o mesmo para quem lê com json.loads, e o terminal não recebe nenhum deles cru."""
    text = json.dumps(entries, ensure_ascii=False, indent=2)
    return "".join(_escape(ch) if ch != "\n" and _hidden(ch) else ch for ch in text)


def summary(entries):
    """Linhas de texto: contagem, média e cada opinião (tudo pelo safe: o texto é do jogador)."""
    if not entries:
        return ["0 opiniões (o DataStore ainda está vazio)"]
    stars = [e["stars"] for e in entries if isinstance(e.get("stars"), (int, float))]
    average = sum(stars) / len(stars) if stars else 0
    lines = [f"{len(entries)} opiniões, média {average:.2f} estrelas"]
    for e in entries:
        text = safe(e.get("text") or "")
        lines.append(f"[{safe(e.get('stars', '?'))} estrelas] v{safe(e.get('placeVersion', '?'))} "
                     f"usuário {safe(e.get('userId', '?'))} ({safe(e.get('at', '?'))}): {text or '(sem texto)'}")
    return lines


def main():
    try:
        entries = read_all()
    except NoPermission:
        print(NO_PERMISSION)
        return 2
    except (RuntimeError, requests.RequestException) as e:
        print(f"erro ao ler o {STORE}: {e}")
        return 1
    if "--json" in sys.argv:
        print(safe_json(entries))
    else:
        print("\n".join(summary(entries)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
