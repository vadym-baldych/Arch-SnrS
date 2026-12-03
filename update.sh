#!/usr/bin/env bash
# Pull the latest version of this repo and apply it to this PC.
# Same as ./install.sh update. Extra arguments limit it to those steps.
exec "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/install.sh" update "$@"
