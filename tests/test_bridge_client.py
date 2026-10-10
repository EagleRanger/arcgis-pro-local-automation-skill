"""Offline stdlib tests: random loopback mock ports; never connects to GIS."""
import importlib.util
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('bridge_client', ROOT / 'arcgis-pro-local-automation/scripts/bridge_client.py')
client = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(client)


class MockBridge:
    def __init__(self, handler):
        self.handler = handler
        self.calls = []
        self.socket = socket.socket()
        self.socket.bind(('127.0.0.1', 0))
        self.socket.listen()
        self.socket.settimeout(.05)
        self.port = self.socket.getsockname()[1]
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.serve, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *unused):
        self.stop.set()
        self.thread.join(1)
        self.socket.close()

    def serve(self):
        while not self.stop.is_set():
            try:
                sock, _ = self.socket.accept()
            except socket.timeout:
                continue
            with sock:
                data = b''
                while b'\n' not in data:
                    chunk = sock.recv(65536)
                    if not chunk:
                        break
                    data += chunk
                if not data:
                    continue
                request = json.loads(data.split(b'\n')[0])
                self.calls.append(request)
                result = self.handler(request)
                if result is not None:
                    try:
                        sock.sendall(result if isinstance(result, bytes) else (json.dumps(result) + '\n').encode())
                    except OSError:
                        pass


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.project = self.root / 'source.aprx'
        self.project.touch()
        self.receipt = self.root / 'receipt.jsonl'
        self.current = self.project

    def tearDown(self):
        self.temp.cleanup()

    def handler(self, request):
        command = request['command']
        data = {'pid': 123} if command == 'ping' else {'path': str(self.current)}
        if command == 'save_project':
            self.current = Path(request['params']['save_as_path'])
            data = {'saved': str(self.current)}
        return {'id': request['id'], 'success': True, 'data': data}

    def args(self, port, command='get_project_info', params=None, write=False, extra=()):
        argv = ['--port', str(port), '--pid', '123', '--command', command,
                '--params-json', json.dumps(params or {})]
        if write:
            argv += ['--allow-write', '--expected-project', str(self.project),
                     '--receipt', str(self.receipt), '--output-root', str(self.root)]
        return client.parser().parse_args(argv + list(extra))

    def test_read_success(self):
        with MockBridge(self.handler) as server:
            code, result = client.run(self.args(server.port))
            self.assertEqual(code, 0)
            self.assertEqual([r['command'] for r in server.calls], ['ping', 'get_project_info'])
            self.assertEqual(result['data']['path'], str(self.project))

    def test_remote_failure(self):
        def handler(request):
            if request['command'] == 'ping':
                return self.handler(request)
            return {'id': request['id'], 'success': False, 'error': 'password=do-not-echo'}
        with MockBridge(handler) as server:
            code, result = client.run(self.args(server.port))
            self.assertEqual(code, 1)
            self.assertNotIn('do-not-echo', json.dumps(result))

    def test_wrong_id(self):
        with MockBridge(lambda r: {'id': r['id'] + 1, 'success': True}) as server:
            code, result = client.run(self.args(server.port))
            self.assertEqual((code, result['status']), (2, 'UNKNOWN_OUTCOME'))
            self.assertEqual(len(server.calls), 1)

    def test_disconnect_no_retry(self):
        with MockBridge(lambda r: None) as server:
            self.assertEqual(client.run(self.args(server.port))[0], 2)
            self.assertEqual(len(server.calls), 1)

    def test_timeout_no_retry(self):
        def handler(request):
            time.sleep(.2)
            return self.handler(request)
        with MockBridge(handler) as server:
            self.assertEqual(client.run(self.args(server.port, extra=['--timeout', '.05']))[0], 2)
            self.assertEqual(len(server.calls), 1)

    def test_total_deadline(self):
        def handler(request):
            time.sleep(.07)
            return self.handler(request)
        with MockBridge(handler) as server:
            started = time.monotonic()
            self.assertEqual(client.run(self.args(server.port, extra=['--timeout', '.1']))[0], 2)
            self.assertLess(time.monotonic() - started, .18)

    def test_wrong_pid(self):
        with MockBridge(self.handler) as server:
            code, _ = client.run(self.args(server.port, extra=['--pid', '456']))
            self.assertEqual(code, 3)
            self.assertEqual([r['command'] for r in server.calls], ['ping'])

    def test_host_refused_before_connect(self):
        with MockBridge(self.handler) as server:
            self.assertEqual(client.run(self.args(server.port, extra=['--host', 'example.com']))[0], 3)
            self.assertEqual(server.calls, [])

    def test_mutation_refused_without_authority(self):
        with MockBridge(self.handler) as server:
            self.assertEqual(client.run(self.args(server.port, 'activate_map', {'map_name': 'Map'}))[0], 3)
            self.assertEqual(server.calls, [])

    def test_license_and_unknown_disabled(self):
        for name, params in [('check_extension', {'extension': 'Spatial'}), ('execute_arcpy_code', {})]:
            with MockBridge(self.handler) as server:
                self.assertEqual(client.run(self.args(server.port, name, params, True))[0], 3)
                self.assertEqual(server.calls, [])

    def test_project_mismatch(self):
        self.current = self.root / 'other.aprx'
        with MockBridge(self.handler) as server:
            code, _ = client.run(self.args(server.port, 'activate_map', {'map_name': 'Map'}, True))
            self.assertEqual(code, 3)
            self.assertEqual([r['command'] for r in server.calls], ['ping', 'get_project_info'])
        self.assertEqual(json.loads(self.receipt.read_text().splitlines()[-1])['status'], 'BLOCKED_BEFORE_MUTATION')

    def test_output_boundary_and_existing(self):
        for target in [self.root.parent / 'escape.aprx', self.project]:
            with MockBridge(self.handler) as server:
                self.assertEqual(client.run(self.args(server.port, 'save_project', {'save_as_path': str(target)}, True))[0], 3)
                self.assertEqual(server.calls, [])

    def test_save_as_identity_changes(self):
        target = self.root / 'copy.aprx'
        with MockBridge(self.handler) as server:
            code, result = client.run(self.args(server.port, 'save_project', {'save_as_path': str(target)}, True))
            self.assertEqual(code, 0)
            self.assertEqual(result['current_project'], str(target))
            self.assertEqual([r['command'] for r in server.calls], ['ping', 'get_project_info', 'save_project', 'get_project_info'])
        self.assertEqual(len(self.receipt.read_text().splitlines()), 2)

    def test_post_write_mismatch_is_unknown(self):
        def handler(request):
            if request['command'] == 'activate_map':
                self.current = self.root / 'other.aprx'
            return self.handler(request)
        with MockBridge(handler) as server:
            code, result = client.run(self.args(server.port, 'activate_map', {'map_name': 'Map'}, True))
            self.assertEqual((code, result['status']), (2, 'UNKNOWN_OUTCOME'))
            self.assertEqual(sum(r['command'] == 'activate_map' for r in server.calls), 1)

    def test_receipt_exclusive(self):
        self.receipt.write_text('preserve')
        with MockBridge(self.handler) as server:
            self.assertEqual(client.run(self.args(server.port, 'activate_map', {'map_name': 'Map'}, True))[0], 3)
            self.assertEqual(server.calls, [])
        self.assertEqual(self.receipt.read_text(), 'preserve')

    def test_discovery_no_guess_and_single_instance(self):
        instances = self.root / 'instances'
        instances.mkdir()
        with MockBridge(self.handler) as server:
            (instances / 'one.json').write_text(json.dumps({'pid': 123, 'port': server.port}))
            args = client.parser().parse_args(['--command', 'get_project_info', '--instances-dir', str(instances)])
            self.assertEqual(client.run(args)[0], 0)
            (instances / 'two.json').write_text(json.dumps({'pid': 456, 'port': 12345}))
            self.assertEqual(client.run(args)[0], 3)
            self.assertEqual(len(server.calls), 2)

    def test_gp_allowlist_output_and_no_checkout(self):
        invalid = [
            {'tool_name': 'analysis.Delete', 'args': ['x']},
            {'tool_name': 'analysis.Buffer', 'args': ['x', str(self.root.parent / 'escape.shp'), '10 Meters']},
            {'tool_name': 'analysis.Buffer', 'args': ['x', str(self.root / 'out.shp'), '10 Meters'], 'overwrite': True},
            {'tool_name': 'analysis.Buffer', 'args': ['x', str(self.root / 'out.shp'), '10 Meters'], 'checkout_extension': 'Spatial'},
            {'tool_name': 'analysis.Buffer', 'args': ['x', str(self.root / 'data.gdb/out'), '10 Meters']},
        ]
        for params in invalid:
            with MockBridge(self.handler) as server:
                self.assertEqual(client.run(self.args(server.port, 'run_geoprocessing_tool', params, True))[0], 3)
                self.assertEqual(server.calls, [])

    def test_gp_named_valid_and_forces_no_overwrite(self):
        params = {'tool_name': 'analysis.Clip', 'parameters': {'in_features': 'x', 'clip_features': 'y', 'out_feature_class': str(self.root / 'out.shp')}}
        with MockBridge(self.handler) as server:
            self.assertEqual(client.run(self.args(server.port, 'run_geoprocessing_tool', params, True))[0], 0)
            call = next(r for r in server.calls if r['command'] == 'run_geoprocessing_tool')
            self.assertIs(call['params']['overwrite'], False)

    def test_gp_sidecar_blocks(self):
        (self.root / 'out.dbf').touch()
        params = {'tool_name': 'analysis.Buffer', 'args': ['x', str(self.root / 'out.shp'), '10 Meters']}
        with MockBridge(self.handler) as server:
            self.assertEqual(client.run(self.args(server.port, 'run_geoprocessing_tool', params, True))[0], 3)
            self.assertEqual(server.calls, [])

    def test_schema_offline_and_credential_redaction(self):
        args = client.parser().parse_args(['--schema', 'save_project'])
        self.assertEqual(client.run(args)[0], 0)
        self.assertEqual(client.redact({'access_token': 'value'}), {'access_token': '[REDACTED]'})

    def test_write_needs_explicit_pid_and_receipt(self):
        with MockBridge(self.handler) as server:
            args = self.args(server.port, 'activate_map', {'map_name': 'Map'}, True)
            args.pid = None
            self.assertEqual(client.run(args)[0], 3)
            args.pid = 123
            args.receipt = None
            self.assertEqual(client.run(args)[0], 3)
            self.assertEqual(server.calls, [])

    def test_params_rejected_before_network(self):
        for params in [{'unexpected': 1}, {'map_name': 2}]:
            with MockBridge(self.handler) as server:
                self.assertEqual(client.run(self.args(server.port, 'activate_map', params, True))[0], 3)
                self.assertEqual(server.calls, [])

    def test_export_new_output_and_save_in_place_refused(self):
        with MockBridge(self.handler) as server:
            args = self.args(server.port, 'save_project', {}, True)
            self.assertEqual(client.run(args)[0], 3)
            args = self.args(server.port, 'export_layout',
                             {'layout_name': 'Layout', 'output_path': str(self.root / 'map.png')}, True)
            self.assertEqual(client.run(args)[0], 0)
            self.assertEqual(sum(r['command'] == 'export_layout' for r in server.calls), 1)

    def test_cli_exit_codes_and_help(self):
        executable = [sys.executable, str(ROOT / 'arcgis-pro-local-automation/scripts/bridge_client.py')]
        process = subprocess.run(executable + ['--schema', 'save_project'], capture_output=True, timeout=5)
        self.assertEqual(process.returncode, 0)
        self.assertEqual(json.loads(process.stdout)['status'], 'SCHEMA_ONLY')
        process = subprocess.run(executable + ['--command', 'check_extension'], capture_output=True, timeout=5)
        self.assertEqual(process.returncode, 3)
        process = subprocess.run(executable + ['--help'], capture_output=True, timeout=5)
        self.assertEqual(process.returncode, 0)
        self.assertIn(b'--params-json', process.stdout)
        with MockBridge(self.handler) as server:
            process = subprocess.run(executable + ['--command', 'get_project_info', '--pid', '123',
                                     '--port', str(server.port)], capture_output=True, timeout=5)
            self.assertEqual(process.returncode, 0)
            self.assertEqual(json.loads(process.stdout)['pid'], 123)

    def test_extra_frames_malformed_and_limits(self):
        for handler in [lambda r: b'not-json\n', lambda r: b'{}\n{}\n',
                        lambda r: b'x' * (client.MAX_BYTES + 1)]:
            with MockBridge(handler) as server:
                self.assertEqual(client.run(self.args(server.port))[0], 2)
                self.assertEqual(len(server.calls), 1)


if __name__ == '__main__':
    unittest.main()
