#!/bin/sh
# SPDX-License-Identifier: Apache-2.0
# The drivers against simulated parts. CRAFTCORE: a checkout of craftcore (default: beside this one), for common/mod.h.
set -e
cd "$(dirname "$0")/.."
OUT=$(mktemp -d)
${CC:-cc} -std=c11 -Wall -Wextra -Werror -g -fsanitize=address,undefined -I"${CRAFTCORE:-../craftcore}/common" tests/drivers.c modules/*/*.c -o "$OUT/drivers"
"$OUT/drivers"
rm -rf "$OUT"
