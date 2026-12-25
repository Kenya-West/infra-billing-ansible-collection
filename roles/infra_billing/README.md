# infra_billing

Reads or reconciles [infra-billing](https://github.com/mishkatik/infra-billing)
records from the controller and prints a credential-safe report. The `pull`
entry point updates existing billing values in `host_vars` files instead.

```yaml
- name: Preview or apply billing records
  hosts: localhost
  gather_facts: false
  roles:
    - role: kenyawest.infra_billing.infra_billing
      vars:
        infra_billing_api_url: https://billing.example.com
        infra_billing_action: reconcile
        infra_billing_catalog: "{{ my_providers }}"
        infra_billing_hosts: "{{ my_hosts }}"
```

`infra_billing_api_url` is required. The token comes from
`infra_billing_api_token` or the `INFRA_BILLING_API_TOKEN` environment variable.

- Variables: [defaults/main.yml](defaults/main.yml) and
  [meta/argument_specs.yml](meta/argument_specs.yml).
- Data model, behavior and pull examples: the
  [collection README](https://github.com/Kenya-West/infra-billing-ansible-collection#readme).
