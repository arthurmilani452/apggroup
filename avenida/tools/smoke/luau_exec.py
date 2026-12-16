#!/usr/bin/env python3
"""
Roda um script Luau num servidor do Roblox pela Open Cloud (Luau Execution) e devolve o que o script retornou.

    python3 avenida/tools/smoke/luau_exec.py <script.luau>

A chave da API não aparece aqui: o proxy de rede da sessão põe o cabeçalho. Nunca imprima cabeçalhos.
A sessão roda a versão PUBLICADA do lugar e não roda os scripts dele (só o script enviado); a física não roda,
então use raycast/ReadVoxels como verdade de colisão.
"""
import json
import sys
import time

import requests

UNIVERSE = 10788648688
PLACE = 106982818972766
BASE = "https://apis.roblox.com/cloud/v2"


def run(script, timeout="120s", wait=180):
    """Cria a tarefa, espera terminar e devolve (estado, resultados, erro, logs)."""
    url = f"{BASE}/universes/{UNIVERSE}/places/{PLACE}/luau-execution-session-tasks"
    r = requests.post(url, json={"script": script, "timeout": timeout}, timeout=60)
    if r.status_code >= 300:
        raise RuntimeError(f"criar tarefa: HTTP {r.status_code}: {r.text[:500]}")
    path = r.json()["path"]
    started = time.time()
    while True:
        time.sleep(2)
        g = requests.get(f"{BASE}/{path}", timeout=60)
        if g.status_code >= 300:
            raise RuntimeError(f"ler tarefa: HTTP {g.status_code}: {g.text[:500]}")
        task = g.json()
        state = task.get("state")
        if state in ("COMPLETE", "FAILED", "CANCELLED"):
            results = (task.get("output") or {}).get("results") or []
            error = task.get("error")
            logs = None
            if state != "COMPLETE":
                lg = requests.get(f"{BASE}/{path}/logs", timeout=60)
                if lg.status_code < 300:
                    logs = lg.json()
            return state, results, error, logs
        if time.time() - started > wait:
            raise RuntimeError(f"tarefa não terminou em {wait} s (estado {state})")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("uso: luau_exec.py <script.luau>")
    state, results, error, logs = run(open(sys.argv[1], encoding="utf-8").read())
    print(state)
    for item in results:
        print(item)
    if error:
        print("erro:", json.dumps(error, ensure_ascii=False))
    if logs:
        print(json.dumps(logs, ensure_ascii=False)[:4000])
    sys.exit(0 if state == "COMPLETE" else 1)
