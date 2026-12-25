# Contributing to kenyawest.infra_billing

## Setup

Ansible finds the collection only at
`<path>/ansible_collections/kenyawest/infra_billing`, so link the checkout there:

```bash
mkdir -p ~/dev/collections/ansible_collections/kenyawest
ln -s "$PWD" ~/dev/collections/ansible_collections/kenyawest/infra_billing
export ANSIBLE_COLLECTIONS_PATH=~/dev/collections PYTHONPATH=~/dev/collections
```

Set these variables only in shells used for development. Projects that install
the collection from Galaxy then keep using the released copy.

## Layout

- `plugins/action/` - the implementation of `records` and `pull`.
- `plugins/modules/` - their documentation.
- `plugins/plugin_utils/model.py` - validation and projection, no network.
- `plugins/plugin_utils/report.py` - the credential-safe report.
- `plugins/plugin_utils/host_files.py` - in-place YAML edits.
- `roles/infra_billing/` - the variable-driven role.
- `tests/unit/` - unit tests; `tests/mock/` - the role against a mock API.

## Tests

```bash
tests/run.sh
ansible-test sanity --docker default   # from a real, not symlinked, path
```

Messages that reach `public_error` or the report must never contain credentials
or raw API errors. The tests assert this.

## Releasing

1. Add fragments to `changelogs/fragments/` and bump `version` in `galaxy.yml`.
2. Run `uvx antsibull-changelog release`.
3. Commit, tag `vX.Y.Z`, push both, and wait for CI.
4. Create the GitHub release: `gh release create vX.Y.Z --generate-notes`.
5. Publish the tagged commit. The importer runs the same checks as Galaxy,
   which rejects a collection only after the upload:

   ```bash
   ansible-galaxy collection build
   uvx --with ansible-core --from galaxy-importer python -m galaxy_importer.main kenyawest-infra_billing-X.Y.Z.tar.gz
   ansible-galaxy collection publish kenyawest-infra_billing-X.Y.Z.tar.gz --token <galaxy-api-key>
   ```

Never commit the Galaxy API key.
