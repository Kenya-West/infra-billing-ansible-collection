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
module: pull
short_description: Pull billing data into existing host_vars files
description:
  - Matches infra-billing services to hosts and updates the billing values that
    already exist in each host's YAML file on the controller.
  - Edits are made in place and keep comments, quoting and layout.
  - Never creates or removes files or keys, and makes no network requests.
version_added: "1.0.0"
author:
  - Kenya-West (@Kenya-West)
options:
  services:
    description: Services as returned in C(gathered.services) by M(kenyawest.infra_billing.records).
    type: list
    elements: dict
    required: true
  hosts:
    description:
      - Hosts to update, each with C(name) and C(file), the path of the YAML
        file that holds the host's C(infrastructure) mapping.
    type: list
    elements: dict
    required: true
attributes:
  check_mode:
    description: Reports the changes without writing.
    support: full
  diff_mode:
    description: Shows the file differences.
    support: full
seealso:
  - module: kenyawest.infra_billing.records
'''

EXAMPLES = r'''
- name: Read billing records
  kenyawest.infra_billing.records:
    api_url: https://billing.example.com
    token: "{{ vault_billing_token }}"
  register: billing

- name: Update host files
  kenyawest.infra_billing.pull:
    services: "{{ billing.gathered.services }}"
    hosts:
      - name: vendor-de-1
        file: "{{ inventory_dir }}/host_vars/vendor-de-1/infrastructure.yml"
'''

RETURN = r'''
lines:
  description: One line per change, skipped host or warning.
  type: list
  elements: str
  returned: success
counts:
  description: Totals C(hosts), C(changed), C(skipped) and C(billing_services_without_host).
  type: dict
  returned: success
reports:
  description: Details per host.
  type: list
  elements: dict
  returned: success
unmatched_services:
  description: Names of the services no host matched.
  type: list
  elements: str
  returned: success
'''
