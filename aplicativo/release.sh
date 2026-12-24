#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
node --test src/account.test.js
npm run build
bash android/build.sh
node package-web.mjs
(cd build && sha256sum Gospel-Cred-Demo.apk > SHA256SUMS)
cp build/SHA256SUMS dist/
