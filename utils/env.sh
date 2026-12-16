#!/usr/bin/env bash
# Sourceable environment setup for headless/Colab agent sessions in this repo.
#
# Usage (from any directory; must be sourced, not executed):
#   source utils/env.sh
#
# Intentionally has no `set -e`/`exit`: it runs in the caller's shell. Setting
# the two uv variables keeps caches and the virtualenv off Google Drive FUSE,
# where uv's temp-file renames fail (root AGENTS.md headless rule).
# shellcheck shell=bash

_beets_utils_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$_beets_utils_dir/.." && pwd)"
export REPO_ROOT
export PATH="$HOME/.local/bin:$PATH"
export UV_CACHE_DIR="${UV_CACHE_DIR:-/tmp/opencode/uv-cache}"
export UV_PROJECT_ENVIRONMENT="${UV_PROJECT_ENVIRONMENT:-/tmp/opencode/beets-wheels-venv}"
unset _beets_utils_dir
