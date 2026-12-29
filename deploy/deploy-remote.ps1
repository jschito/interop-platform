<#
.SYNOPSIS
    Deploy the platform to a server over SSH.

.DESCRIPTION
    Uploads a snapshot of the working tree and brings the compose project up.

    The environment file is NOT taken from the repository. The source of truth is
    <SharedDir>/deploy.env on the server; this script copies it
    into the release tree before running compose, so secrets never travel in the
    archive and a redeploy cannot silently overwrite them.

    Prerequisite, once per server (needs root, so run it by hand):
        sudo mkdir -p /srv/interop/{current,shared}
        sudo chown -R <you>:<you> /srv/interop

    The data directory is deliberately NOT in that list. It is created and given
    to uid 10001 by this script, because that is the user the API and worker run
    as — a bind mount keeps the host's ownership, so handing it to the login user
    instead makes every upload answer 500 and every job die as "Internal worker
    error", with nothing failing until someone actually uses the platform.

    Addresses are parameters on purpose: the repository contains no host
    inventory. Put yours in an SSH config alias.

    Create <SharedDir>/deploy.env once: deploy/init_env.py --output deploy.env,
    then copy it to the server (docs/CONFIGURATION.md has the commands). By default the stack is the
    base file alone, behind a Traefik the server already runs; for the bundled
    Caddy pass both files with -ComposeFile.

.EXAMPLE
    ./deploy/deploy-remote.ps1 -RemoteHost user@server

.EXAMPLE
    # A server without a reverse proxy of its own:
    ./deploy/deploy-remote.ps1 -RemoteHost user@server `
        -ComposeFile deploy/docker-compose.yml, deploy/docker-compose.standalone.yml

.EXAMPLE
    # Through a jump host, when the target is not directly reachable:
    ./deploy/deploy-remote.ps1 -RemoteHost user@server -GatewayHost user@jump-host

.EXAMPLE
    # Restart with the images already built:
    ./deploy/deploy-remote.ps1 -RemoteHost user@server -NoBuild
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$RemoteHost,
    [string]$GatewayHost = "",
    [string]$RemoteDir = "/srv/interop/current",
    [string]$SharedDir = "/srv/interop/shared",
    [string]$ProjectName = "interop",
    # The compose files of the stack, the base file first.
    [string[]]$ComposeFile = @("deploy/docker-compose.yml"),
    # The Docker network of the server's Traefik; checked unless the bundled
    # Caddy is used.
    [string]$TraefikNetwork = "traefik_default",
    # Skip the image build and only restart with the current images.
    [switch]$NoBuild
)

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
$archivePath = Join-Path $env:TEMP "interop-deploy.tgz"
$remoteArchive = "~/interop-deploy.tgz"
$composeArgs = ($ComposeFile | ForEach-Object { "-f $_" }) -join " "
# With the bundled Caddy there is no Traefik network to look for.
$traefikCheck = if (($ComposeFile -join " ") -match "standalone") { "" } else { $TraefikNetwork }

function Invoke-Remote([string]$Command) {
    # The script is base64-encoded before it is handed to ssh. PowerShell rebuilds the
    # argument string for native executables and mangles embedded quotes and
    # parentheses on the way, which turns a perfectly good shell script into
    # "syntax error near unexpected token". Encoding sidesteps the whole problem:
    # the only characters that reach ssh are [A-Za-z0-9+/=].
    # PowerShell here-strings use CRLF. base64 preserves them faithfully, and bash
    # then trips over the trailing \r on every line ("syntax error near unexpected
    # token $'do\r'"). Normalise to LF before encoding.
    $unix = $Command -replace "`r`n", "`n"
    $encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($unix))
    $remote = "printf %s $encoded | base64 -d | bash -s"

    # docker compose writes build progress to stderr, and Windows PowerShell wraps
    # every stderr line from a native executable in an ErrorRecord. With
    # $ErrorActionPreference = 'Stop' that aborts the deploy on the first progress
    # line. Drop to 'Continue' around the call and judge success by the exit code,
    # which is the only reliable signal here.
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        if ([string]::IsNullOrWhiteSpace($GatewayHost)) {
            ssh $RemoteHost $remote
        }
        else {
            ssh -J $GatewayHost $RemoteHost $remote
        }
    }
    finally {
        $ErrorActionPreference = $previous
    }
    if ($LASTEXITCODE -ne 0) { throw "Remote command failed with exit code $LASTEXITCODE" }
}

function Invoke-Native([scriptblock]$Action, [string]$What) {
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try { & $Action } finally { $ErrorActionPreference = $previous }
    if ($LASTEXITCODE -ne 0) { throw "$What failed with exit code $LASTEXITCODE" }
}

# The models and example data are a git submodule. A clone without it would deploy a
# platform with no course files (or silently keep the server's old ones).
if (-not (Test-Path (Join-Path $repoRoot "shared_data/README.md"))) {
    throw "shared_data/ is empty. Run: git submodule update --init"
}

Write-Host "==> Creating source archive from $repoRoot"
if (Test-Path $archivePath) { Remove-Item $archivePath -Force }

# GNU tar — the one Git for Windows puts first on PATH — parses an archive name
# containing a colon as "host:path" and tries to open a connection to a machine
# called "C". --force-local turns that off. Windows' own bsdtar has neither the
# misfeature nor the flag, so it is only added when the tar in use accepts it.
$tarLocal = @()
if ((& tar --help 2>&1 | Out-String) -match '--force-local') {
    $tarLocal = @('--force-local')
}

Push-Location $repoRoot
try {
    # courses/ and logs/ hold participant data from the legacy workflow and have no
    # business on the server; .localdata is the local test database.
    Invoke-Native { tar @tarLocal --exclude-vcs `
        --exclude "frontend/node_modules" `
        --exclude "frontend/dist" `
        --exclude "backend/.venv" `
        --exclude "backend/**/__pycache__" `
        --exclude "deploy/.env" `
        --exclude "deploy.env" `
        --exclude "deploy/.localdata" `
        --exclude "courses" `
        --exclude "logs" `
        --exclude ".idea" `
        -czf $archivePath . } 'tar' 
}
finally {
    Pop-Location
}
Write-Host "    archive: $([math]::Round((Get-Item $archivePath).Length / 1MB, 1)) MB"

Write-Host "==> Checking remote prerequisites"
Invoke-Remote @"
set -e
for d in '$RemoteDir' '$SharedDir'; do
  if [ ! -d "`$d" ]; then
    echo "MISSING: `$d"
    echo "Run once on the server:"
    echo "  sudo mkdir -p /srv/interop/current /srv/interop/shared"
    echo "  sudo chown -R \`$USER:\`$USER /srv/interop"
    exit 1
  fi
done
if [ ! -f '$SharedDir/deploy.env' ]; then
  echo "MISSING: $SharedDir/deploy.env (the settings of this server)"
  echo 'Create it with deploy/init_env.py --output deploy.env and copy it there;'
  echo 'docs/CONFIGURATION.md has the commands.'
  exit 1
fi

# Settings the release needs. Checked here, before the archive is unpacked: outside
# development the API and the worker refuse to start without an operator, and a
# deploy that finds this out after compose has replaced the containers leaves the site
# down. Only the names are looked at; no value is printed.
env_has() { grep -q -E "^`$1=[\"']?[^\"' ]" '$SharedDir/deploy.env'; }
env_mode=`$(sed -n 's/^ENVIRONMENT=//p' '$SharedDir/deploy.env' | tail -1 | tr -d '"' | tr -d '\r')
if [ "`$env_mode" != dev ]; then
  missing=''
  for key in OPERATOR_NAME OPERATOR_PLACE OPERATOR_EMAIL; do
    env_has "`$key" || missing="`$missing `$key"
  done
  if [ -n "`$missing" ]; then
    echo "MISSING in $SharedDir/deploy.env:`$missing"
    echo 'The legal pages and the terms of use speak for the operator; see the block'
    echo '"operator" in deploy/.env.example. Nothing was changed on the server.'
    exit 1
  fi
fi
env_has COURSE_DB_PUBLIC_HOST || echo 'NOTE: COURSE_DB_PUBLIC_HOST is not set: participants are shown APP_HOST as the address of the course database.'
if [ -n '$traefikCheck' ]; then
  docker network inspect '$traefikCheck' >/dev/null 2>&1 || { echo 'MISSING: Docker network $traefikCheck (Traefik). Without Traefik, pass the standalone overlay with -ComposeFile.'; exit 1; }
fi

# The API and the worker run as uid 10001. A bind mount keeps the *host's*
# ownership, so if the directory belongs to anyone else every write fails at
# runtime — uploads answer 500, jobs die as "Internal worker error" — and none
# of it shows up until someone actually uses the platform.
#
# Done from a throwaway root container rather than with sudo, so a deploy needs
# no interactive password. Owning the directory is the fix; chowning it to the
# login user (which an earlier version of these instructions advised) is exactly
# the thing that breaks it.
DATA_ROOT=`$(sed -n 's/^DATA_ROOT=//p' '$SharedDir/deploy.env' | tail -1 | tr -d '"')
if [ -z "`$DATA_ROOT" ]; then DATA_ROOT=/data/interop; fi
docker run --rm -v "`$DATA_ROOT/files":/data alpine:3.20 \
  sh -c 'mkdir -p /data/uploads /data/outputs /data/material && chown -R 10001:10001 /data' >/dev/null
echo "data dir ready: `$DATA_ROOT/files (uid 10001)"
echo 'prerequisites OK'
"@

Write-Host "==> Uploading archive"
if ([string]::IsNullOrWhiteSpace($GatewayHost)) {
    Invoke-Native { scp $archivePath "${RemoteHost}:$remoteArchive" } 'scp'
}
else {
    Invoke-Native { scp -J $GatewayHost $archivePath "${RemoteHost}:$remoteArchive" } 'scp'
}

$buildFlag = if ($NoBuild) { "" } else { "--build" }

Write-Host "==> Extracting and starting services"
Invoke-Remote @"
set -e
tar -xzf $remoteArchive -C '$RemoteDir'

# shared_data/ is the course material: the server holds exactly what the deployed
# working copy holds (the archive is packed from it, so normally: what git holds).
# Unpacking only adds and overwrites, so a file deleted or renamed in git would
# stay behind and still be offered as a course file. Remove what the archive does
# not contain, and say so. If the archive lists nothing under shared_data/
# (a broken archive), nothing is removed.
LC_ALL=C tar -tzf $remoteArchive | sed -nE 's#^(\./)?shared_data/##p' | grep -v '/`$' | LC_ALL=C sort > /tmp/interop-shared.keep
if [ -s /tmp/interop-shared.keep ] && [ -d '$RemoteDir/shared_data' ]; then
  ( cd '$RemoteDir/shared_data' && find . -type f | sed 's#^\./##' | LC_ALL=C sort ) > /tmp/interop-shared.have
  LC_ALL=C comm -13 /tmp/interop-shared.keep /tmp/interop-shared.have | while IFS= read -r f; do
    rm -f -- "$RemoteDir/shared_data/`$f" && echo "shared_data: removed `$f (no longer in git)"
  done
  find '$RemoteDir/shared_data' -mindepth 1 -type d -empty -delete
else
  echo 'shared_data: archive lists no course material - nothing removed'
fi
rm -f /tmp/interop-shared.keep /tmp/interop-shared.have
rm -f $remoteArchive
cd '$RemoteDir'

# compose reads env_file: .env relative to the compose file, so materialise the
# shared env into the release tree rather than keeping a second copy of secrets.
cp '$SharedDir/deploy.env' deploy/.env
chmod 600 deploy/.env

docker compose -p $ProjectName $composeArgs --env-file deploy/.env config -q
docker compose -p $ProjectName $composeArgs --env-file deploy/.env up -d $buildFlag
docker compose -p $ProjectName $composeArgs --env-file deploy/.env ps
"@

Write-Host "==> Health check"
# The API publishes no host port (the proxy reaches it on the proxy network), so the
# check runs inside the container. Retry: `up -d` returns as soon as the container
# is started, while the API is still applying migrations, so a single immediate
# probe reports a false failure on every first deploy.
Invoke-Remote @"
for i in `$(seq 1 30); do
  if docker exec ${ProjectName}-api-1 python -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:8000/api/healthz")' 2>/dev/null; then
    echo "api healthy after `${i}s"
    exit 0
  fi
  sleep 1
done
echo 'api did not become healthy within 30s'
docker logs --tail 30 ${ProjectName}-api-1
exit 1
"@

Write-Host "==> Done. Open the platform in a browser to verify."
