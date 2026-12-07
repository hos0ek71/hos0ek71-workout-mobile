#!/usr/bin/env bash
set -euo pipefail

sdk=$(cd "${1:?Usage: prepare-ios-simulator-sdk.sh FLUTTER_SDK}" && pwd -P)
source_file=packages/flutter_tools/lib/src/ios/simulators.dart
# Remove this backport once the pinned Flutter release includes flutter/flutter#193142.
if [[ $(git -C "$sdk" rev-parse HEAD) != 7ba05ddf9b7af365a5d690bd7c42718d74a17a75 ]]; then
  echo 'Expected the project Flutter 3.50.2 checkout.' >&2
  exit 1
fi

source_hash=$(shasum -a 256 < "$sdk/$source_file")
if [[ ${source_hash%% *} != e9b6ca158d2c85c644ccfa6e89292430edcb32e93b1e44f7ec7b99b1b07cc92c ]]; then
  if ! git -C "$sdk" diff --quiet HEAD -- "$source_file"; then
    echo "Local changes in $source_file. Use a clean project SDK." >&2
    exit 1
  fi
  patch_file=$(mktemp "${TMPDIR:-/tmp}/workout-flutter.XXXXXXXX")
  trap 'rm -f -- "$patch_file"' EXIT
  curl --fail --silent --show-error --location --retry 2 \
    https://github.com/flutter/flutter/commit/c3ed85ef987759ee54a6bce275490cde2a238dc1.patch -o "$patch_file"
  echo "31ff005d55f21527520575335ce30627726b11fe12b6672a3b5e98cefe3d1efb  $patch_file" | shasum -a 256 -c
  git -C "$sdk" apply --include="$source_file" "$patch_file"
fi

# The next Flutter invocation must compile the tool even if this SDK already has a cached snapshot.
rm -f -- "$sdk/bin/cache/flutter_tools.stamp"
