#!/usr/bin/env bash
# Sets versionName and versionCode in android/app/build.gradle. Used by BOTH workflows
# (build-android.yml for the APK, release-aab.yml for the Google Play AAB).
#
#   tools/set-android-version.sh <apk|aab> [path/to/build.gradle]
#
# versionName: from version.properties (VERSION_NAME).
# versionCode: one counter shared by both workflows, so codes never collide or go backwards:
#     versionCode = 2 * (seconds since 2026-01-01 00:00 UTC) + slot      (slot: apk = 0, aab = 1)
#   * it always increases with build time, whichever workflow builds;
#   * an APK and an AAB can never get the same code (even and odd numbers);
#   * it is far above every code the old scheme produced (github.run_number, at most a few
#     dozen), so phones and Play Console accept the update;
#   * it stays under Google Play's limit 2,100,000,000 until the year 2059.
# SOURCE_DATE_EPOCH (seconds) may be set to pin the time, e.g. for a test.
set -euo pipefail

SLOT_NAME="${1:-}"
GRADLE="${2:-android/app/build.gradle}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROPS="$ROOT/version.properties"

case "$SLOT_NAME" in
  apk) SLOT=0 ;;
  aab) SLOT=1 ;;
  *) echo "usage: $0 <apk|aab> [build.gradle]" >&2; exit 2 ;;
esac

NAME=$(grep -E '^VERSION_NAME=' "$PROPS" | head -1 | cut -d= -f2- | tr -d '[:space:]')
if ! [[ "$NAME" =~ ^[0-9]+(\.[0-9]+){1,2}$ ]]; then
  echo "::error::VERSION_NAME in version.properties must look like 5.7 or 5.7.1 (found '$NAME')" >&2
  exit 1
fi

EPOCH_2026=1767225600                      # 2026-01-01T00:00:00Z
NOW="${SOURCE_DATE_EPOCH:-$(date -u +%s)}"
SECS=$(( NOW - EPOCH_2026 ))
if [ "$SECS" -le 0 ]; then echo "::error::clock is before 2026" >&2; exit 1; fi
CODE=$(( SECS * 2 + SLOT ))
if [ "$CODE" -gt 2100000000 ]; then
  echo "::error::versionCode $CODE is above Google Play's limit -- change the scheme in $0" >&2
  exit 1
fi

[ -f "$GRADLE" ] || { echo "::error::$GRADLE not found" >&2; exit 1; }
sed -i -E "s/versionName \"[^\"]*\"/versionName \"$NAME\"/; s/versionCode [0-9]+/versionCode $CODE/" "$GRADLE"
grep -q "versionName \"$NAME\"" "$GRADLE" || { echo "::error::could not set versionName in $GRADLE" >&2; exit 1; }
grep -q "versionCode $CODE\b" "$GRADLE" || { echo "::error::could not set versionCode in $GRADLE" >&2; exit 1; }
echo "versionName $NAME, versionCode $CODE ($SLOT_NAME)"
grep -n "versionName\|versionCode" "$GRADLE"
