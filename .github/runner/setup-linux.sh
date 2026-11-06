#!/usr/bin/env bash
# Dedicated, non-production Ubuntu host only. Never place Judge assets here.
set -euo pipefail
set +x
umask 077

mode="${1:-check}"
repo='olala95/allgongnengyixue'
runner_dir="$HOME/fm-actions-runner"
scratch_dir=''
registration_token=''
cleanup() {
  unset registration_token
  if [[ -n "$scratch_dir" ]]; then rm -rf -- "$scratch_dir"; fi
}
trap cleanup EXIT
stop() { printf 'STOP: %s\n' "$*" >&2; exit 1; }

[[ "$mode" == check || "$mode" == install || "$mode" == prepare || "$mode" == register || "$mode" == start ]] || stop 'Use check, install, prepare, register, or start.'
[[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]] || stop 'Use an x64 Linux guest or dedicated Linux test machine.'
[[ "$EUID" -ne 0 ]] || stop 'Run as a dedicated non-root test user; do not use sudo bash.'
[[ -r /etc/os-release ]] || stop 'Cannot identify Linux distribution.'
. /etc/os-release
[[ "${ID:-}" == ubuntu && ( "${VERSION_ID:-}" == 22.04 || "${VERSION_ID:-}" == 24.04 ) ]] || stop 'This installer supports Ubuntu 22.04/24.04 only.'
[[ -z "${GH_TOKEN:-}${GITHUB_TOKEN:-}${GH_ENTERPRISE_TOKEN:-}" ]] || stop 'Remove personal GitHub tokens from this dedicated Runner environment.'
[[ ! -s "${GH_CONFIG_DIR:-$HOME/.config/gh}/hosts.yml" ]] || stop 'Use a dedicated test user without an Owner GitHub CLI login.'

check_tools() {
  local missing=0 tool
  for tool in git curl tar sha256sum python3 docker psql pg_isready; do
    if command -v "$tool" >/dev/null 2>&1; then
      printf 'TOOL_OK %s\n' "$tool"
    else
      printf 'TOOL_MISSING %s\n' "$tool"
      missing=1
    fi
  done
  return "$missing"
}

check_docker() {
  local endpoint os_type
  if [[ -n "${DOCKER_HOST:-}" ]]; then
    endpoint="$DOCKER_HOST"
  else
    endpoint="$(docker context inspect --format '{{.Endpoints.docker.Host}}')"
  fi
  [[ "$endpoint" == unix://* ]] || stop 'Docker must use a local Unix socket; remote Docker endpoints are refused.'
  os_type="$(docker info --format '{{.OSType}}')" || stop 'Local Docker is not accessible to this user.'
  [[ "$os_type" == linux ]] || stop 'Docker must run Linux containers.'
  docker compose version >/dev/null || stop 'Docker Compose plugin is required for physical role-isolation tests.'
  printf 'DOCKER_LOCAL_LINUX_OK\n'
}

if [[ "$mode" == check ]]; then
  printf 'CHECK_ONLY: no package installation, registration, or service changes.\n'
  printf 'OS=%s ARCH=%s\n' "$PRETTY_NAME" "$(uname -m)"
  free -m 2>/dev/null || true
  check_tools || stop 'Dependencies are missing. On a dedicated test guest, use install after reviewing this script.'
  check_docker
  printf 'HOST_PREFLIGHT_PASS: this is not Runner registration or a workflow PASS.\n'
  exit 0
fi

if [[ "$mode" == start ]]; then
  [[ -f "$runner_dir/.runner" && -x "$runner_dir/run.sh" ]] || stop 'Runner has not been configured.'
  python3 - "$runner_dir/.runner" "$repo" <<'PY'
import json, sys
config = json.load(open(sys.argv[1], encoding='utf-8-sig'))
expected = 'https://github.com/' + sys.argv[2]
if str(config.get('gitHubUrl', '')).rstrip('/') != expected:
    raise SystemExit('STOP: configured Runner belongs to a different repository.')
PY
  check_docker
  cd "$runner_dir"
  exec ./run.sh
fi

if [[ "$mode" == register ]]; then
  [[ -x "$runner_dir/config.sh" && ! -e "$runner_dir/.runner" ]] || stop 'Use a prepared, unregistered Runner directory.'
  [[ -x "$HOME/ci-python/bin/python" ]] || stop 'The dedicated Python 3.12 virtual environment must be provisioned first.'
  export PATH="$HOME/ci-python/bin:$PATH"
  export RUNNER_TOOL_CACHE="$HOME/tool-cache"
  python -I -c 'import sys; assert sys.version_info[:2] == (3,12), "CI requires Python 3.12"'
  check_tools
  check_docker
  printf 'Use only the one-hour registration token for https://github.com/%s.\n' "$repo"
  read -r -s -p 'Repository Runner registration token (hidden): ' registration_token
  printf '\n'
  [[ -n "$registration_token" ]] || stop 'Registration token is empty.'
  cd "$runner_dir"
  ./config.sh --unattended --url "https://github.com/$repo" --token "$registration_token" \
    --name "fm-ci-$(hostname | tr -cd 'A-Za-z0-9-' | cut -c1-32)" --labels fm-ci --work _work
  unset registration_token
  touch "$runner_dir/.ready"
  printf 'REGISTERED_FOR_REPOSITORY: the VM systemd path unit may now start the Runner. Verify Online/Idle separately.\n'
  exit 0
fi

[[ ! -e "$runner_dir" ]] || stop 'Runner directory already exists. Review it; use start to reuse this repository registration.'
printf 'PREPARE: this must be an isolated test guest, without production credentials or Judge-private files.\n'
if [[ "$mode" == install ]]; then
  sudo -v
  sudo apt-get update
  sudo apt-get install -y ca-certificates curl git tar python3 python3-venv docker.io postgresql-client
  if ! docker info >/dev/null 2>&1; then
    sudo systemctl start docker || stop 'Start the local Linux Docker engine, then rerun install.'
  fi
  if ! docker info >/dev/null 2>&1; then
    printf '\nDocker group membership grants control equivalent to root inside this guest.\n'
    read -r -p 'Type ALLOW_DOCKER_ACCESS to add this dedicated guest user to docker: ' consent
    [[ "$consent" == ALLOW_DOCKER_ACCESS ]] || stop 'Docker permission change was not authorized.'
    sudo usermod -aG docker "$(id -un)"
    printf 'Sign out of the Linux guest and sign in again before continuing.\n'
    exit 0
  fi
fi
check_tools
check_docker
scratch_dir="$(mktemp -d "${TMPDIR:-/tmp}/fm-runner.XXXXXXXX")"
curl --fail --location --proto '=https' --proto-redir '=https' --tlsv1.2 --retry 2 \
  --output "$scratch_dir/release.json" https://api.github.com/repos/actions/runner/releases/latest
python3 - "$scratch_dir/release.json" "$scratch_dir/asset.tsv" <<'PY'
import json, re, sys
release = json.load(open(sys.argv[1], encoding='utf-8'))
tag = release.get('tag_name', '')
if not re.fullmatch(r'v\d+\.\d+\.\d+', tag):
    raise SystemExit('STOP: unexpected official Runner release tag.')
name = 'actions-runner-linux-x64-' + tag[1:] + '.tar.gz'
assets = [a for a in release.get('assets', []) if a.get('name') == name]
if len(assets) != 1:
    raise SystemExit('STOP: official Linux x64 asset is missing or ambiguous.')
asset = assets[0]
url = asset.get('browser_download_url', '')
expected_url = 'https://github.com/actions/runner/releases/download/' + tag + '/' + name
digest = asset.get('digest') or ''
if url != expected_url or not re.fullmatch(r'sha256:[0-9a-f]{64}', digest):
    raise SystemExit('STOP: official HTTPS asset URL or published SHA256 digest could not be verified.')
with open(sys.argv[2], 'w', encoding='utf-8') as f:
    f.write(url + '\t' + digest.split(':', 1)[1] + '\n')
PY
IFS=$'\t' read -r asset_url asset_sha < "$scratch_dir/asset.tsv"
curl --fail --location --proto '=https' --proto-redir '=https' --tlsv1.2 --retry 2 \
  --output "$scratch_dir/runner.tar.gz" "$asset_url"
printf '%s  %s\n' "$asset_sha" "$scratch_dir/runner.tar.gz" | sha256sum --check --status || stop 'Runner archive checksum failed; nothing was registered.'
mkdir -m 700 "$runner_dir"
tar -xzf "$scratch_dir/runner.tar.gz" -C "$runner_dir"
cd "$runner_dir"
if [[ "$mode" == prepare ]]; then
  ./bin/Runner.Listener --version
  printf 'RUNNER_PREPARED_NOT_REGISTERED: preinstalled VM dependencies; no sudo, no token or service changes.\n'
  exit 0
fi
sudo ./bin/installdependencies.sh
printf '\nIn your normal signed-in browser, open this repository: Settings > Actions > Runners > New self-hosted runner > Linux > x64.\n'
printf 'Copy only the short-lived registration token from its configuration command. Never paste a PAT, password, or token into chat.\n'
read -r -s -p 'Paste the repository Runner registration token here (hidden input): ' registration_token
printf '\n'
[[ -n "$registration_token" ]] || stop 'Registration token is empty.'
runner_name="fm-ci-$(hostname | tr -cd 'A-Za-z0-9-' | cut -c1-32)"
./config.sh --unattended --url "https://github.com/$repo" --token "$registration_token" \
  --name "$runner_name" --labels fm-ci --work _work
unset registration_token
printf '\nRunner registered for this repository with label fm-ci. Starting in the foreground.\n'
printf 'Keep this terminal open; Ctrl+C stops task acceptance. No system service was installed.\n'
cleanup
scratch_dir=''
exec ./run.sh
