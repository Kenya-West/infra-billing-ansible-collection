# kenyawest.infra_billing

Ansible collection for [infra-billing](https://github.com/mishkatik/infra-billing),
a self-hosted tracker of infrastructure costs. It keeps providers, accounts,
servers and domains in infra-billing in line with your inventory, and can pull
prices and due dates back into your `host_vars` files.

It does not install infra-billing itself.

## Contents

| Name | Type | Purpose |
| --- | --- | --- |
| `kenyawest.infra_billing.records` | module | Read all records, or reconcile declared ones |
| `kenyawest.infra_billing.pull` | module | Update existing billing values in `host_vars` files |
| `kenyawest.infra_billing.infra_billing` | role | Both of the above, driven by variables, with a printed report |

Everything runs on the controller; managed hosts are never contacted.

## Compatibility

Connector kinds and credential rules follow the **infra-billing 0.73.0** API.
Requires ansible-core 2.15 or newer and Python 3.9 or newer on the controller.

## Installation

```bash
ansible-galaxy collection install kenyawest.infra_billing
```

Or in `requirements.yml`:

```yaml
collections:
  - name: kenyawest.infra_billing
    version: ">=1.0.0"
```

## Quick start

Create an API token in the infra-billing UI and export it as
`INFRA_BILLING_API_TOKEN`, or set `infra_billing_api_token` from Vault.

```yaml
- name: Keep infra-billing in line with the inventory
  hosts: localhost
  gather_facts: false
  roles:
    - role: kenyawest.infra_billing.infra_billing
      vars:
        infra_billing_api_url: https://billing.example.com
        infra_billing_action: reconcile
        infra_billing_catalog:
          vendor:
            name: Example Hosting
            login_url: https://my.vendor.example
            accounts:
              main:
                connection:
                  type: api
                  driver: billmgr
                  api_url: https://my.vendor.example/billmgr
                  credentials:
                    username: "{{ vault_vendor_username }}"
                    password: "{{ vault_vendor_password }}"
        infra_billing_hosts:
          - name: vendor-de-1
            country_code: DE
            infrastructure:
              provider: vendor
              account: main
              service_id: "91046"
            binding:
              enabled: true
              project_uuid: 00000000-0000-0000-0000-000000000001
```

Run it with `--check` first: it sends only GET requests and prints one line per
planned `CREATE`, `UPDATE` or `SYNC`.

All role variables are in
[defaults/main.yml](roles/infra_billing/defaults/main.yml) and described in
[argument_specs.yml](roles/infra_billing/meta/argument_specs.yml).

## Data model

### Catalog

`infra_billing_catalog` maps provider keys to `name`, optional `login_url`, and
`accounts`. Provider and account keys are lowercase identifiers.

| Field | Where | Default |
| --- | --- | --- |
| connector kind | `accounts.<a>.connection.driver` | `manual` unless `type: api` |
| connector URL | `accounts.<a>.connection.api_url` | connector default |
| provider display name | `<provider>.infra_billing.name` | catalog `name` |
| provider UUID to adopt | `<provider>.infra_billing.uuid` | match by name |
| account UUID to adopt | `accounts.<a>.infra_billing.uuid` | match by label |
| account label | `accounts.<a>.infra_billing.label` (may be `null`) | account key |

Accounts with the same provider identity form one infra-billing provider and
must share one driver. To split a vendor into several infra-billing providers,
give each account its own `infra_billing.provider: {uuid, name}`; it replaces the
provider-level block. One identity cannot span two catalog providers.

### Credentials

Keys of `accounts.<a>.connection.credentials`: `token`, `username`, `password`,
`totp_secret`, `api_password`, `secret_key`, `account_id`, `project_name`,
`panel_id`, `email`, `web_password`.

A new account needs `token`, except:

| Driver | Needed to create an account |
| --- | --- |
| `manual` | nothing |
| `billmgr`, `hostbill` | `api_url`, `username`, `password` |
| `beget`, `doubleservers`, `hostvds` | `username`, `password` |
| `selectel` | `account_id`, `username`, `password` |
| `porkbun`, `spaceship`, `aws` | `token`, `secret_key` |
| `cloudru` | `account_id` (agreement ID), `token` (key ID), `secret_key` |
| `googlecloud` | `account_id` (BigQuery export table), `project_name`, `token` (service account JSON key) |
| `vkcloud` | `account_id` (project ID), `username`, `password` |
| `4vps` | `panel_id`, `token` |

For `hostvds`, `email` and `web_password` are optional but go together, and
`totp_secret` needs both. `api_url` may only be `https://hostvds.com` or
`https://cloudcore.ru`.

`tubehosting` takes an API key in `token`. A `username`, `password` or
`totp_secret` left over from an older catalog is not sent.

`project_name` is optionally the Object Storage tenant for `cloudru` and the
billing project PID for `vkcloud`.

`api_url` is sent only for `billmgr`, `hostbill`, `hostvds`, `vdsina`, `aeza`,
`ishosting` and `serverspace`; infra-billing does not store it for other drivers.

The API never returns secrets, so stored ones are left alone and only missing
ones are sent. Set `infra_billing_rotate_credentials: true` to replace them.

### Hosts

Each entry of `infra_billing_hosts` has `name`, an optional uppercase
`country_code`, and two mappings:

```yaml
infrastructure:
  provider: vendor          # catalog keys
  account: main
  service_id: "91046"       # the provider's own ID, used to match connector services
  service_url: https://my.vendor.example/service/91046   # optional
  type: vps                 # optional
  active: true              # optional
  notes: anything           # optional
  billing:                  # required for manual accounts
    amount: "5.00"
    currency: EUR
    interval: {every: 1, unit: month}
    next_due_at: "2027-01-01T00:00:00Z"   # optional
binding:
  enabled: true             # nothing is exported without this
  project_uuid: 00000000-0000-0000-0000-000000000001
  uuid: null                # optional service UUID to adopt
  name: vendor-de-1         # optional, defaults to the host name
```

Intervals are 1 hour, day, month, year or once, or 3 months. Others are
rejected; costs are never converted.

### Domains

`infra_billing_domains` maps domain names to the same fields as
`infrastructure`; `infra_billing_domain_bindings` maps them to the same fields as
`binding`.

## Behavior

- **Additive.** Nothing is deleted, and records you do not declare are left alone.
- **Connector data wins.** For services managed by a connector only the project
  and description are written; price, dates, name and type stay as imported.
- **Missing connector services** are imported by syncing their account, then
  matched by `service_id`. This affects the whole account: other services,
  balances and payment history may be refreshed too. Set
  `infra_billing_sync_missing_services: false` to forbid it.
- **Full refresh.** `infra_billing_sync_all_accounts: true` syncs every enabled
  connector account on each run, so it always reports a change. If some
  accounts fail, the rest are still processed and the play fails at the end.
- **Scope.** By default every catalog account is reconciled. With
  `infra_billing_include_unused_accounts: false` only accounts used by enabled
  hosts and domains are.
- **Check mode** cannot test provider credentials or predict what a sync imports.
- **Provider kind** cannot be changed in place. To move a retired connector to
  manual billing, point its `infra_billing` identity at a manual provider, or
  give it a new name, and declare verified `billing` for its hosts.
- **Privacy.** Raw input and results are always censored. The report and
  expected errors name records and fields, never credentials.

## Reading and pulling

With `infra_billing_action: read` the role stores `providers`, `services` and
`projects` in the `infra_billing_gathered` fact.

The `pull` entry point goes the other way and updates files on the controller:

```yaml
- name: Pull prices and due dates into host_vars
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Update host files
      ansible.builtin.include_role:
        name: kenyawest.infra_billing.infra_billing
        tasks_from: pull
      vars:
        infra_billing_api_url: https://billing.example.com
        infra_billing_pull_hosts:
          - name: vendor-de-1
            file: "{{ inventory_dir }}/host_vars/vendor-de-1/infrastructure.yml"
```

The file must hold the host data under `infrastructure`, and its export settings,
if any, under `infra_billing_service`:

- Updated: `infrastructure.billing.{amount,currency,interval,next_due_at}` and
  `infra_billing_service.{project_uuid,uuid}`, only where the key already exists.
- Matched by `infra_billing_service.uuid`, else `infrastructure.service_id`, else
  service name. Ambiguous matches are skipped.
- Comments, quoting and layout are kept. Missing, symlinked, vault-encrypted or
  invalid files are skipped with a warning.
- No backup is made; preview with `--check --diff`.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
