#!/usr/bin/env bash
set -eu
usage() {
  echo 'Usage: bash copilot.sh [--basic | --chat | --check] [--proxy http://HOST:PORT]' >&2
  exit 2
}
basic=0
chat=0
check=0
proxy=''
while (( $# )); do
  case $1 in
    --basic) basic=1 ;;
    --chat) chat=1 ;;
    --check) check=1 ;;
    --proxy)
      [[ -z $proxy && ${2-} =~ ^http://([a-zA-Z0-9][a-zA-Z0-9.-]*):([1-9][0-9]{0,4})$ ]] || usage
      (( BASH_REMATCH[2] <= 65535 )) || usage
      proxy=$2
      shift ;;
    *) usage ;;
  esac
  shift
done

if (( basic )); then
  (( !chat && !check )) || usage
  command -v node >/dev/null || { echo 'Basic needs Node.js 22+ and Microsoft Edge.' >&2; exit 1; }
  exec node "$(dirname "$0")/basic.cjs" "$proxy"
fi
if (( chat )); then
  (( !check )) || usage
  script="$(dirname "$0")/chat.py"
  [[ -f $script ]] || { echo 'Missing chat.py next to copilot.sh' >&2; exit 1; }
  if command -v py >/dev/null; then
    exec py -3 -I -u -X utf8 "$script" "$proxy"
  fi
  for runtime in python3 python; do
    if command -v "$runtime" >/dev/null && "$runtime" -I -u -X utf8 -c 'import sys;sys.exit(sys.version_info < (3,8))' 2>/dev/null; then
      exec "$runtime" -I -u -X utf8 "$script" "$proxy"
    fi
  done
  echo 'Python 3.8+ required for chat' >&2
  exit 1
fi
if (( check )); then
  failed=0
  for host in copilot.cloud.microsoft login.microsoftonline.com login.live.com; do
    if code=$(curl -q --proxy "$proxy" --noproxy "" -sS -o /dev/null --connect-timeout 5 --max-time 12 -w '%{http_code}' "https://$host/"); then
      printf '%s HTTP %s\n' "$host" "$code"
      [[ $code == [23]?? ]] || failed=1
    else
      printf '%s connection failed\n' "$host" >&2
      failed=1
    fi
  done
  exit "$failed"
fi
command -v powershell.exe >/dev/null || { echo 'Run with Git Bash on Windows.' >&2; exit 1; }
export COPILOT_HTTP_PROXY="$proxy"
export MSYS2_ARG_CONV_EXCL='*'
powershell.exe -NoProfile -NonInteractive -Command '
  $ErrorActionPreference = "Stop"
  $url = "https://copilot.cloud.microsoft/"
  if (!$env:COPILOT_HTTP_PROXY) {
    Start-Process $url
    exit 0
  }
  $edge = @(${env:ProgramFiles(x86)}, $env:ProgramFiles, $env:LOCALAPPDATA) |
    Where-Object { $_ } |
    ForEach-Object { Join-Path $_ "Microsoft\Edge\Application\msedge.exe" } |
    Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } |
    Select-Object -First 1
  if (!$edge) { throw "Microsoft Edge not found" }
  $endpoint = $env:COPILOT_HTTP_PROXY.Substring(7).Replace(":", "_")
  $profile = Join-Path $env:LOCALAPPDATA "CopilotProxy\$endpoint"
  & $edge "--user-data-dir=$profile" "--proxy-server=$env:COPILOT_HTTP_PROXY" "--no-first-run" $url
'
