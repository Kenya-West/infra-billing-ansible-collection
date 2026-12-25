# -*- coding: utf-8 -*-
# Copyright (c) 2026, Kenya-West (https://github.com/Kenya-West)
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Controller-only, pull-only sync: infra-billing -> existing host_vars files.

Never creates or deletes files, never contacts the network, never adds keys.
It only rewrites the value text of keys that already exist in a host's own
infrastructure file, keeping comments, quoting and layout. Supports --check and
--diff (nothing is written in check mode).
"""
import json

from ansible.plugins.action import ActionBase
from ansible.utils.display import Display
from ansible_collections.kenyawest.infra_billing.plugins.plugin_utils.host_files import process_host

display = Display()


class ActionModule(ActionBase):
    TRANSFERS_FILES = False
    _requires_connection = False
    _supports_check_mode = True

    def run(self, tmp=None, task_vars=None):
        result = super().run(tmp, task_vars)
        dummy, params = self.validate_argument_spec(argument_spec={
            'services': {'type': 'list', 'elements': 'dict', 'required': True},
            'hosts': {'type': 'list', 'elements': 'dict', 'required': True},
        })
        params = json.loads(json.dumps(params))
        check_mode = self._task.check_mode
        claimed, reports, diffs, lines = {}, [], [], []
        for entry in params['hosts']:
            report, before, after = process_host(entry, params['services'], claimed, check_mode)
            reports.append(report)
            if report['status'] == 'skipped':
                message = 'Skipping ' + report['host'] + ': ' + report['reason']
                display.warning(message)
                lines.append('SKIP ' + report['host'] + ': ' + report['reason'])
            for w in report.get('warnings', []):
                display.warning(report['host'] + ': ' + w)
                lines.append('WARN ' + report['host'] + ': ' + w)
            for c in report['changes']:
                lines.append(('WOULD UPDATE ' if check_mode else 'UPDATE ') + report['host'] + ' '
                             + c['field'] + ': ' + str(c['from']) + ' -> ' + str(c['to']))
            if after is not None:
                diffs.append({'before': before, 'after': after,
                              'before_header': report['file'], 'after_header': report['file']})
                if not check_mode:
                    # Rewrite in place (same inode/mode); the file is known to exist.
                    with open(report['file'], 'w', encoding='utf-8') as handle:
                        handle.write(after)
        changed = [r for r in reports if r['status'] in ('updated', 'would update')]
        matched = {r['service'] for r in reports if r.get('service')}
        unmatched = [s for s in params['services'] if s.get('uuid') not in matched]
        result.update(
            changed=bool(changed), reports=reports, lines=lines,
            counts={'hosts': len(reports), 'changed': len(changed),
                    'skipped': sum(r['status'] == 'skipped' for r in reports),
                    'billing_services_without_host': len(unmatched)},
            unmatched_services=[s.get('name') for s in unmatched])
        if diffs:
            result['diff'] = diffs
        return result
