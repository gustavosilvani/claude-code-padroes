# PreToolUse hook (Bash|PowerShell): recusa comando que usa /tmp como caminho.
# No Windows, /tmp do Git Bash nao e o mesmo diretorio para Python, PowerShell e node.
# Exit 2 => stderr volta para o Claude refazer o comando no scratchpad.
import json
import re
import sys

# /tmp como segmento de caminho: nao precedido de letra, digito ou outro segmento
# ("x/tmp", "./tmp", "~/tmp", "tmpdir" e "/tmpfiles" passam; " /tmp/x", "'/tmp'",
# "C:/tmp" e "${TMPDIR:-/tmp}" nao).
PADRAO = re.compile(r"(?<![\w./~])/tmp(?=[/\s\"';|)&>}]|$)")

try:
    comando = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))["tool_input"]["command"]
except Exception:
    sys.exit(0)

if isinstance(comando, str) and PADRAO.search(comando):
    sys.stderr.write(
        "TMP: nao use /tmp neste Windows - o caminho muda entre Git Bash, Python e PowerShell. "
        "Grave no scratchpad da sessao (o diretorio indicado no system prompt) e refaca o comando.\n"
    )
    sys.exit(2)
