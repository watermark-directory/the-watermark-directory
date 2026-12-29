#!/usr/bin/env bash
# Offline tests use a stub CLI and synthetic values. No stack or token required.
set -euo pipefail
cd "$(dirname "$0")"
sandbox="$(mktemp -d)"
trap 'rm -rf "$sandbox"' EXIT
export PATH="$sandbox:$PATH"
cat > "$sandbox/pulumi" <<'EOF'
#!/usr/bin/env bash
set -eu
case "$*" in
  'config --json')
    case "$MODE" in
      unavailable) exit 4 ;;
      default) echo '{}' ;;
      *) printf '{"watermark-deploy:preservePagesConfig":{"value":"%s"}}\n' "$MODE" ;;
    esac ;;
  'config set --secret watermark-deploy:'*)
    actual="$(cat && printf .)"
    [[ "$actual" == "$EXPECTED." ]] || exit 5
    echo 'synthetic input matched' >&2
    exit 42 ;; # stop before pulumi up
  *) exit 6 ;;
esac
EOF
printf '#!/bin/sh\nexit 7\n' > "$sandbox/curl"
chmod +x "$sandbox/pulumi" "$sandbox/curl"

expect_stop() {
  local expected="$1" status=0 output
  shift
  output="$(printf '%s' "$INPUT" | bash ./rotate.sh "$@" 2>&1)" || status=$?
  [[ "$status" != 0 && "$output" == *"$expected"* && "$output" != *"fixture-secret"* ]] ||
    { echo "Unexpected rotation result for $* in mode $MODE" >&2; exit 1; }
}

export MODE=true INPUT=$'fixture-secret\r\n' EXPECTED=fixture-secret
for key in anthropicApiKey honeycombApiKey tipsAppId tipsAppPrivateKey earlyAccessSecret; do
  expect_stop 'preservePagesConfig is enabled' set "$key"
done
expect_stop 'preservePagesConfig is enabled' turnstile --yes
expect_stop 'synthetic input matched' set unsubSecret
MODE=unavailable expect_stop 'cannot verify Pages ownership' turnstile
MODE=invalid expect_stop 'invalid preservePagesConfig' set tipsAppId
MODE=false expect_stop 'synthetic input matched' set anthropicApiKey
MODE=default expect_stop 'synthetic input matched' set tipsAppId
MODE=false INPUT=$'\r\n' expect_stop 'empty value' set anthropicApiKey
INPUT=$'fixture-secret\nsecond-line\n\n'
MODE=false EXPECTED="$INPUT" expect_stop 'synthetic input matched' set tipsAppPrivateKey
echo "Offline rotation checks passed"
