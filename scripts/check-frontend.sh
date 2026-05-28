#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../frontend"
npx tsc --noEmit
