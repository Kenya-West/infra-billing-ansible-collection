#!/usr/bin/env bash
# Unit tests, then the role against a mock API. The checkout must be reachable
# as ansible_collections/kenyawest/infra_billing through both PYTHONPATH and
# ANSIBLE_COLLECTIONS_PATH (see CONTRIBUTING.md).
set -euo pipefail
cd "$(dirname "$0")"
python3 -m unittest discover -s unit/plugins/action -v
python3 -m unittest discover -s unit/plugins/plugin_utils -v
python3 mock/test_role.py -v
