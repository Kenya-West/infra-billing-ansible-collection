#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2026, Kenya-West (https://github.com/Kenya-West)
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

# Documentation only: the implementation is the action plugin of the same name,
# which runs on the controller.

from __future__ import absolute_import, division, print_function
__metaclass__ = type

DOCUMENTATION = r'''
---
module: records
short_description: Read or reconcile infra-billing records
description:
  - Reads providers, accounts, services and projects, or additively reconciles
    declared providers, accounts, hosts and domains with them.
  - Runs on the controller. No connection to the managed host is made, and
    nothing is ever deleted, charged or topped up.
  - Every change is planned and validated before the first write.
version_added: "1.0.0"
author:
  - Kenya-West (@Kenya-West)
options:
  api_url:
    description: Base URL of infra-billing, without the C(/api) suffix.
    type: str
    required: true
  token:
    description: Bearer API token, created in the infra-billing UI.
    type: str
    required: true
  action:
    description:
      - V(read) returns all records; V(reconcile) applies the declared data.
    type: str
    choices: [read, reconcile]
    default: read
  catalog:
    description:
      - Providers keyed by a stable identifier, each with a C(name) and C(accounts).
      - Optional C(infra_billing) blocks declare the UUIDs, names and labels
        used in infra-billing when the defaults do not match.
    type: dict
    default: {}
  include_unused_accounts:
    description:
      - Also reconcile catalog accounts that no enabled host or domain uses.
    type: bool
    default: false
  hosts:
    description:
      - Hosts to export as services.
      - Each entry has C(name), C(infrastructure), C(binding) and optionally C(country_code).
    type: list
    elements: dict
    default: []
  domains:
    description: Domain data keyed by lowercase domain name.
    type: dict
    default: {}
  domain_bindings:
    description: Export settings (C(enabled), C(project_uuid), C(uuid)) keyed by domain name.
    type: dict
    default: {}
  sync_all_accounts:
    description:
      - Refresh every enabled non-manual account in infra-billing, including
        accounts absent from O(catalog). This is never a no-op.
    type: bool
    default: false
  sync_missing_services:
    description:
      - Import missing connector services through an account sync, only when needed.
    type: bool
    default: true
  return_records:
    description: Return the resolved service UUID of every exported record.
    type: bool
    default: false
  rotate_credentials:
    description:
      - Replace stored account secrets with the declared ones. Secrets cannot
        be read back, so without this they are only sent when missing.
    type: bool
    default: false
  validate_certs:
    description: Validate TLS certificates.
    type: bool
    default: true
  timeout:
    description: HTTP timeout in seconds. Account syncs wait at least 150 seconds.
    type: int
    default: 30
  allow_http:
    description: Allow unencrypted HTTP. For local tests only.
    type: bool
    default: false
attributes:
  check_mode:
    description: Plans changes with GET requests only.
    support: full
  diff_mode:
    description: Changes are listed in RV(report) instead.
    support: none
notes:
  - The result is always censored as with C(no_log), because it can hold
    credentials and private data. Register it and print RV(report) or
    RV(public_error).
'''

EXAMPLES = r'''
- name: Read billing records
  kenyawest.infra_billing.records:
    api_url: https://billing.example.com
    token: "{{ vault_billing_token }}"
  register: billing

- name: Export one server
  kenyawest.infra_billing.records:
    api_url: https://billing.example.com
    token: "{{ vault_billing_token }}"
    action: reconcile
    catalog:
      vendor:
        name: Example Hosting
        accounts:
          main:
            connection:
              type: manual
    hosts:
      - name: vendor-de-1
        country_code: DE
        infrastructure:
          provider: vendor
          account: main
          billing:
            amount: "5.00"
            currency: EUR
            interval: {every: 1, unit: month}
        binding:
          enabled: true
          project_uuid: 00000000-0000-0000-0000-000000000001
  register: billing

- name: Show what changed
  ansible.builtin.debug:
    msg: "{{ billing.report.lines }}"
'''

RETURN = r'''
gathered:
  description: The C(providers), C(services) and C(projects) lists as the API returns them.
  type: dict
  returned: when O(action=read)
report:
  description: Credential-safe report; C(lines) has one line per counted API operation.
  type: dict
  returned: success
counts:
  description: Planned or applied C(creates), C(updates) and C(syncs).
  type: dict
  returned: success
records:
  description: Resolved C(host), C(uuid) and C(project_uuid) of every exported record.
  type: list
  elements: dict
  returned: when O(return_records=true)
sync_failed:
  description: Number of accounts whose sync failed; the others were still attempted.
  type: int
  returned: when a full refresh partially failed
public_error:
  description: Failure message that is safe to print.
  type: str
  returned: on expected validation and request failures
'''
