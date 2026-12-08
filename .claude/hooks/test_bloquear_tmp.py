# Casos do hook bloquear-tmp.py. Rodar: python .claude/hooks/test_bloquear_tmp.py
# O caminho proibido e montado em tempo de execucao para o proprio comando que roda
# este teste nao ser recusado pelo hook.
import json
import pathlib
import subprocess
import sys

HOOK = pathlib.Path(__file__).with_name("bloquear-tmp.py")
T = "/" + "tmp"

CASOS = [
    (f"ls {T}/x", 2),
    (f"cat {T}/a.json", 2),
    (f"python x.py > {T}/out.txt", 2),
    (f'd="{T}"; ls $d', 2),
    (f"cd {T} && ls", 2),
    ("out=${TMPDIR:-" + T + "}/x", 2),
    (f"ls C:{T}", 2),
    ("echo tmpdir", 0),
    ("ls C:/Users/x/AppData/Local/Temp", 0),
    (f"ls /c/Users/x{T}/a", 0),
    (f"ls {T}files", 0),
    (f"ls .{T} ~{T}", 0),
    ("grep -n tmp foo.txt", 0),
]


def rodar(entrada: bytes) -> int:
    return subprocess.run([sys.executable, str(HOOK)], input=entrada, capture_output=True).returncode


falhas = 0
for comando, esperado in CASOS:
    obtido = rodar(json.dumps({"tool_input": {"command": comando}}).encode())
    if obtido != esperado:
        falhas += 1
        print(f"FALHA exit={obtido} esperado={esperado}: {comando}")
if rodar(b"nao e json") != 0:
    falhas += 1
    print("FALHA: entrada invalida deveria liberar (exit 0)")

print(f"{len(CASOS) + 1 - falhas}/{len(CASOS) + 1} casos ok")
sys.exit(1 if falhas else 0)
