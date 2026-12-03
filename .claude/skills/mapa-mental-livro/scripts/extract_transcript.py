"""Claude Code: extrai do registro da sessão (~/.claude/projects/<proj>/<sessão>.jsonl) todas as respostas de
mcp__Mindomo__read_diagram e salva cada uma como <id>.json. Uso: python3 -I extract_transcript.py <sessao.jsonl> <pasta_saida>"""
import json, sys, os
src, out = sys.argv[1], sys.argv[2]
found = {}
def walk(o):
    if isinstance(o, dict):
        for v in o.values(): walk(v)
    elif isinstance(o, list):
        for v in o: walk(v)
    elif isinstance(o, str) and o.startswith('{"id":"') and '"topics":[' in o[:80]:
        try:
            d = json.loads(o); found[d["id"]] = d
        except Exception: pass
for line in open(src, encoding="utf-8"):
    try: walk(json.loads(line))
    except Exception: pass
for k, d in found.items():
    json.dump(d, open(os.path.join(out, k + ".json"), "w"), ensure_ascii=False)
    print(k, d["topics"][0]["title"][:70])
