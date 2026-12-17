#!/usr/bin/env python3
"""
Lê as opiniões do botão "Opinião" (DataStore Feedback_v1) pela Open Cloud (Data Stores) e imprime um resumo.

    python3 avenida/tools/feedback/ler.py            # contagem, média de estrelas e os textos, do mais novo ao mais velho
    python3 avenida/tools/feedback/ler.py --json     # as mesmas entradas em JSON (uma lista)

A chave da API não aparece aqui: o proxy de rede põe o cabeçalho (veja tools/smoke/luau_exec.py). Nunca imprima
cabeçalhos. A chave precisa da permissão de Data Stores (ler entradas) para este universo; sem ela o script avisa
numa linha e sai com 2 (é uma configuração do dono, no Creator Hub).
"""
import json
import sys

import requests

UNIVERSE = 10788648688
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


def summary(entries):
    """Linhas de texto: contagem, média e cada opinião."""
    if not entries:
        return ["0 opiniões (o DataStore ainda está vazio)"]
    stars = [e["stars"] for e in entries if isinstance(e.get("stars"), (int, float))]
    average = sum(stars) / len(stars) if stars else 0
    lines = [f"{len(entries)} opiniões, média {average:.2f} estrelas"]
    for e in entries:
        text = (e.get("text") or "").replace("\n", " ")
        lines.append(f"[{e.get('stars', '?')} estrelas] v{e.get('placeVersion', '?')} usuário {e.get('userId', '?')} "
                     f"({e.get('at', '?')}): {text or '(sem texto)'}")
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
        print(json.dumps(entries, ensure_ascii=False, indent=2))
    else:
        print("\n".join(summary(entries)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
