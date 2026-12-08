# PostToolUse hook (Edit|Write): valida UTF-8 e detecta mojibake em arquivos editados.
# Motivo: bug recorrente de encoding corrompeu acentos (pt-BR) e quebrou o CI.
# Exit 2 => stderr volta para o Claude corrigir antes de prosseguir.

$ErrorActionPreference = 'Stop'

try {
    $payload = [Console]::In.ReadToEnd() | ConvertFrom-Json
    $filePath = $payload.tool_input.file_path
} catch {
    exit 0
}

if (-not $filePath -or -not (Test-Path -LiteralPath $filePath)) { exit 0 }

$textExts = @('.cs', '.ts', '.html', '.scss', '.css', '.json', '.md', '.xml', '.csproj', '.props', '.targets', '.yml', '.yaml', '.js', '.sql', '.ps1', '.sh', '.txt', '.resx')
$ext = [IO.Path]::GetExtension($filePath).ToLower()
if ($textExts -notcontains $ext) { exit 0 }

$bytes = [IO.File]::ReadAllBytes($filePath)
if ($bytes.Length -eq 0) { exit 0 }

# 1) UTF-8 valido? (decoder estrito lanca excecao em byte invalido)
try {
    $utf8Strict = New-Object System.Text.UTF8Encoding($false, $true)
    $text = $utf8Strict.GetString($bytes)
} catch {
    [Console]::Error.WriteLine("ENCODING: $filePath nao e UTF-8 valido. Regrave o arquivo em UTF-8 (sem corromper acentos) antes de continuar.")
    exit 2
}

# 2) Mojibake? U+FFFD (replacement char) ou 'A-til' (U+00C3) seguido de U+0080-00BF
#    (padrao classico de UTF-8 lido como Latin-1: o "a" com til de "cao" vira dois caracteres, U+00C3 U+00A3)
$replacementChar = [char]0xFFFD
$mojibakePattern = [string][char]0x00C3 + '[' + [char]0x0080 + '-' + [char]0x00BF + ']'
if ($text.IndexOf($replacementChar) -ge 0 -or [regex]::IsMatch($text, $mojibakePattern)) {
    [Console]::Error.WriteLine("ENCODING: $filePath contem caracteres corrompidos (mojibake/U+FFFD). Corrija os acentos antes de commitar.")
    exit 2
}

exit 0
