# -*- coding: utf-8 -*-
# Copyright (c) 2026, Kenya-West (https://github.com/Kenya-West)
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""End-to-end tests: the real role and plugins against an in-memory HTTP API.

The collection must be reachable through ANSIBLE_COLLECTIONS_PATH.
"""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import threading
import unittest

HERE = Path(__file__).resolve().parent
PROJECT = '00000000-0000-0000-0000-000000000001'
TOKEN = 'PRIVATE-TOKEN'
CATALOG = {'vendor': {'name': 'Vendor', 'accounts': {'main': {'connection': {'type': 'manual'}}}}}
HOST = {
    'name': 'vendor-de-1', 'country_code': 'DE',
    'infrastructure': {'provider': 'vendor', 'account': 'main',
                       'billing': {'amount': '5.00', 'currency': 'EUR', 'interval': {'every': 1, 'unit': 'month'}}},
    'binding': {'enabled': True, 'project_uuid': PROJECT},
}


class MockBilling(HTTPServer):
    def __init__(self):
        super().__init__(('127.0.0.1', 0), Handler)
        self.data = {'providers': [], 'services': [], 'projects': [{'uuid': PROJECT, 'name': 'Project'}]}
        self.failing, self.writes, self.serial = set(), [], 100

    def uuid(self):
        self.serial += 1
        return '00000000-0000-0000-0000-%012d' % self.serial


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, body, status=200):
        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def handle_request(self):
        api, path = self.server, self.path[len('/api'):]
        body = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or '{}')
        if self.headers.get('Authorization') != 'Bearer ' + TOKEN:
            return self.reply({'message': 'PRIVATE-ERROR'}, 401)
        if self.command == 'GET':
            return self.reply(api.data[path[1:]])
        api.writes.append((self.command, path))
        if path.endswith('/sync'):
            failed = path.split('/')[2] in api.failing
            return self.reply({'status': 'error' if failed else 'ok', 'error': 'PRIVATE-ERROR' if failed else None})
        if self.command == 'POST' and path == '/providers':
            account = dict(body.pop('account'), uuid=api.uuid(), isEnabled=True)
            row = dict(body, uuid=api.uuid(), accounts=[account])
            api.data['providers'].append(row)
        elif self.command == 'POST' and path == '/services':
            row = dict(body, uuid=api.uuid(), isManaged=False)
            api.data['services'].append(row)
        else:
            rows = api.data['services'] + api.data['providers'] + [a for p in api.data['providers'] for a in p['accounts']]
            row = next(r for r in rows if r['uuid'] == path.rsplit('/', 1)[1])
            row.update(body)
        return self.reply(row)

    do_GET = do_POST = do_PATCH = handle_request


class RoleTests(unittest.TestCase):
    def setUp(self):
        self.api = MockBilling()
        threading.Thread(target=self.api.serve_forever, daemon=True).start()
        self.addCleanup(self.api.server_close)
        self.addCleanup(self.api.shutdown)
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def play(self, *args, **variables):
        values = {'infra_billing_api_url': 'http://127.0.0.1:%d' % self.api.server_port,
                  'infra_billing_api_token': TOKEN, 'infra_billing_allow_http': True}
        values.update(variables)
        (self.root / 'vars.json').write_text(json.dumps(values))
        (self.root / 'ansible.cfg').write_text('[defaults]\n')
        (self.root / 'inventory.ini').write_text('[billing]\nbilling-server ansible_host=192.0.2.1\n')
        done = subprocess.run(
            ['ansible-playbook', '-i', str(self.root / 'inventory.ini'), str(HERE / 'play.yml'),
             '-e', '@' + str(self.root / 'vars.json')] + list(args),
            env=dict(os.environ, ANSIBLE_NOCOLOR='1', ANSIBLE_CONFIG=str(self.root / 'ansible.cfg')), stdin=subprocess.DEVNULL,
            text=True, capture_output=True, timeout=120, check=False)
        output = done.stdout + done.stderr
        self.assertNotIn('PRIVATE', output)
        return done.returncode, output

    def reconcile(self, *args, **variables):
        return self.play(*args, infra_billing_action='reconcile', infra_billing_catalog=CATALOG,
                         infra_billing_hosts=[HOST], **variables)

    def changed(self, output):
        return int(re.search(r'changed=(\d+)', output).group(1))

    def test_check_then_apply_then_no_op(self):
        code, output = self.reconcile('--check', '-vvv')
        self.assertEqual(code, 0, output)
        self.assertIn('CREATE=2 UPDATE=0 SYNC=0', output)
        self.assertEqual(self.api.writes, [])

        code, output = self.reconcile()
        self.assertEqual(code, 0, output)
        self.assertIn('CREATE service vendor-de-1', output)
        self.assertEqual(self.changed(output), 1)
        self.assertEqual(self.api.writes, [('POST', '/providers'), ('POST', '/services')])

        code, output = self.reconcile()
        self.assertEqual(code, 0, output)
        self.assertIn('No changes.', output)
        self.assertEqual(self.changed(output), 0)

    def test_read_needs_no_catalog_and_writes_nothing(self):
        code, output = self.play()
        self.assertEqual(code, 0, output)
        self.assertIn('Read providers=0 accounts=0 services=0 projects=1', output)
        self.assertEqual(self.api.writes, [])

    def test_partial_sync_failure_prints_report_then_fails(self):
        self.api.data['providers'] = [
            {'uuid': 'p', 'name': 'Cloud', 'kind': 'hetzner', 'accounts': [
                {'uuid': 'bad', 'label': 'bad', 'isEnabled': True}, {'uuid': 'good', 'label': 'good', 'isEnabled': True}]}]
        self.api.failing = {'bad'}
        code, output = self.play(infra_billing_action='reconcile', infra_billing_sync_all_accounts=True)
        self.assertNotEqual(code, 0, output)
        self.assertIn('SYNC=2', output)
        self.assertIn('Cloud/bad (account-wide connector refresh/import) [FAILED', output)
        self.assertIn('1 infra-billing account sync(s) failed', output)

    def test_expected_failures_print_only_the_safe_message(self):
        for entry in ('main', 'pull'):
            code, output = self.play(infra_billing_api_token='PRIVATE-WRONG', role_entry=entry)
            self.assertNotEqual(code, 0, output)
            self.assertIn('infra-billing request failed: GET /providers (HTTP 401)', output)
        bad = json.loads(json.dumps(CATALOG))
        bad['vendor']['accounts']['main']['connection'] = {'type': 'api', 'credentials': {'password': 'PRIVATE-PASSWORD'}}
        code, output = self.play('-vvv', infra_billing_action='reconcile', infra_billing_catalog=bad,
                                 infra_billing_hosts=[HOST])
        self.assertNotEqual(code, 0, output)
        self.assertIn('without a driver', output)
        # A malformed catalog fails argument validation; it must not be echoed.
        code, output = self.play('-vvv', infra_billing_action='reconcile', infra_billing_catalog='PRIVATE-CATALOG')
        self.assertNotEqual(code, 0, output)
        self.assertEqual(self.api.writes, [])

    def test_pull_edits_only_existing_values(self):
        self.api.data['services'] = [{'uuid': PROJECT, 'name': 'vendor-de-1', 'cost': '7.00', 'currency': 'EUR',
                                      'period': 'monthly', 'projectUuid': PROJECT}]
        path = self.root / 'host.yml'
        original = 'infrastructure:\n  provider: vendor\n  billing:\n    amount: "5.00"  # note\n'
        path.write_text(original)
        hosts = [{'name': 'vendor-de-1', 'file': str(path)}]
        code, output = self.play('--check', '--diff', role_entry='pull', infra_billing_pull_hosts=hosts)
        self.assertEqual(code, 0, output)
        self.assertIn('WOULD UPDATE vendor-de-1 infrastructure.billing.amount: 5.00 -> 7.00', output)
        self.assertEqual(path.read_text(), original)
        code, output = self.play(role_entry='pull', infra_billing_pull_hosts=hosts)
        self.assertEqual(code, 0, output)
        self.assertEqual(path.read_text(), original.replace('5.00', '7.00'))
        self.assertEqual(self.api.writes, [])


if __name__ == '__main__':
    unittest.main()
