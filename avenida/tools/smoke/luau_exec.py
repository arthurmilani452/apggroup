#!/usr/bin/env python3
"""
Roda um script Luau num servidor do Roblox pela Open Cloud (Luau Execution) e devolve o que o script retornou.

    python3 avenida/tools/smoke/luau_exec.py <script.luau>

A chave da API não aparece aqui: o proxy de rede da sessão põe o cabeçalho. Nunca imprima cabeçalhos.
A sessão roda a versão PUBLICADA do lugar (ou a do número em AVENIDA_VERSAO, para conferir uma versão salva antes de publicar) e não roda os scripts dele (só o script enviado); a física não roda,
então use raycast/ReadVoxels como verdade de colisão.
"""
import base64
import json
import os
import random
import re
import sys
import time

import requests

UNIVERSE = 10768216418
PLACE = 72045209584971
BASE = "https://apis.roblox.com/cloud/v2"
PATIENCE = 300  # segundos esperando a vez quando o Roblox diz que são pedidos demais (HTTP 429)
PACK_FROM = 250_000  # bytes: script maior que isto vai com os textos longos compactados (o Open Cloud aceita até 1 MiB)
LEAN_FROM = 1_000_000  # bytes já compactados: acima disto ficam de fora os módulos do Shared que a conferência não pede (lean)

# comentário em bloco, comentário de linha, texto em colchetes longos e texto entre aspas ou crases (nessa ordem: ganha o que começa antes)
TOKENS = re.compile(r"--\[(=*)\[.*?\]\1\]|--[^\n]*|\[(=*)\[(.*?)\]\2\]|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`", re.S)
UNPACK = ('local Z_ = (function() local E_ = game:GetService("EncodingService") return game:GetService("HttpService"):JSONDecode(buffer.tostring('
          'E_:DecompressBuffer(E_:Base64Decode(buffer.fromstring("%s")), Enum.CompressionAlgorithm.Zstd))) end)() ')


def lean(script):
    """(o script sem os módulos do SHARED_SOURCES que ninguém nele pede, os nomes dos que saíram). Pedir é Shared.Nome, Parent.Nome ou ("Nome"; o nome entre
    aspas sozinho só conta fora dos módulos (o texto da própria conferência) e em quem pede por nome guardado numa tabela: require(x[nome]). As linhas ficam."""
    start = script.find("local SHARED_SOURCES = {\n")
    if start < 0:
        return script, []
    first = at = script.index("{\n", start) + 2
    rows, entry = [], re.compile(r'\t\{ "(\w+)", \[(=*)\[')
    while m := entry.match(script, at):
        end = script.index("]" + m[2] + "] },\n", m.end()) + len(m[2]) + 6
        rows.append((m[1], script[at:end]))
        at = end
    texts, used, asks = dict(rows), set(), [(script[:first] + script[at:], True)]
    while asks:
        text, loose = asks.pop()
        for name in set(re.findall(r'(?:\(\s*"|\bShared\.|\bParent\.)(\w+)', text)) | (set(re.findall(r'"(\w+)"', text)) if loose else set()):
            if name in texts and name not in used:
                used.add(name)
                asks.append((texts[name], re.search(r"require\([^\n\"]*\[\w+\]", texts[name]) is not None))
    body = "".join(row if name in used else "\n" * row.count("\n") for name, row in rows)
    return script[:first] + body + script[at:], [name for name, _ in rows if name not in used]


def pack(script):
    """O script como ele vai: compactado (squeeze) e, se mesmo assim passar de LEAN_FROM, sem o que ninguém pede (lean)."""
    sent = squeeze(script)
    return squeeze(lean(script)[0]) if len(sent.encode("utf-8")) > LEAN_FROM else sent


def squeeze(script):
    """O mesmo script com os textos longos ([==[ ... ]==], onde vão os fontes do jogo) numa lista só, compactada em zstd: cada um vira
    Z_[n]. As quebras de linha ficam, então o número da linha num erro é o de antes. Script pequeno, ou sem o zstandard: vai como está."""
    if len(script.encode("utf-8")) < PACK_FROM:
        return script
    try:
        import zstandard
    except ImportError:
        return script
    texts, out, at = [], [], 0
    for m in TOKENS.finditer(script):
        if m.group(3) is None:
            continue
        text = m.group(3)
        texts.append(text[1:] if text.startswith("\n") else text)  # o Luau come a primeira quebra de linha
        out += [script[at:m.start()], f"Z_[{len(texts)}]", "\n" * text.count("\n")]
        at = m.end()
    out.append(script[at:])
    data = zstandard.ZstdCompressor(level=19).compress(json.dumps(texts, ensure_ascii=False).encode("utf-8"))
    return UNPACK % base64.b64encode(data).decode("ascii") + "".join(out)


def run(script, timeout="120s", wait=180):
    """Cria a tarefa, espera terminar e devolve (estado, resultados, erro, logs)."""
    version = os.environ.get("AVENIDA_VERSAO", "")  # uma versão salva (ainda não publicada) do lugar; vazio = a publicada
    place = f"{BASE}/universes/{UNIVERSE}/places/{PLACE}" + (f"/versions/{int(version)}" if version else "")
    url = f"{place}/luau-execution-session-tasks"
    body = {"script": pack(script), "timeout": timeout}
    r = requests.post(url, json=body, timeout=60)
    until = time.time() + PATIENCE
    while (r.status_code == 429 or r.status_code >= 500) and time.time() < until:  # pedidos demais neste minuto: espera a vez em vez de perder a conferência
        time.sleep(random.uniform(12, 25))
        r = requests.post(url, json=body, timeout=60)
    if r.status_code >= 300:
        raise RuntimeError(f"criar tarefa: HTTP {r.status_code}: {r.text[:500]}")
    path = r.json()["path"]
    started = time.time()
    while True:
        time.sleep(2)
        g = requests.get(f"{BASE}/{path}", timeout=60)
        if (g.status_code == 429 or g.status_code >= 500) and time.time() - started <= wait:
            time.sleep(random.uniform(4, 9))
            continue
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
