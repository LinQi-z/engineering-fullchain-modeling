# -*- coding: utf-8 -*-
r"""
Logic-level self-test for the Fusion Add-in.

It builds a stub `adsk` package (only the surface ShopFloor.py touches), imports
the real ShopFloor.py against it, and calls each op with fake Fusion objects.
This verifies the parts that live in our code — unit conversion, error mapping,
return shapes, file writing — without Fusion running.

What it does NOT verify: that Fusion itself loads the Add-in, and that the real
adsk objects behave like these fakes. Those need a live Fusion.

Run with Fusion's own interpreter:
  "...\production\<id>\Python\python.exe" tools\插件逻辑自测.py
"""

import importlib.util
import json
import os
import shutil
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ADDIN = os.path.join(HERE, '..', 'shopfloor-bridge', 'addons', 'fusion', 'ShopFloor.py')

STUB_CORE = '''
class CustomEventHandler(object):
    def notify(self, args):
        pass
'''

STUB_FUSION = '''
class MeshRefinementSettings(object):
    MeshRefinementLow = 0
    MeshRefinementMedium = 1
    MeshRefinementHigh = 2


class Design(object):
    @staticmethod
    def cast(value):
        return value
'''

STUB_INIT = ''


# ---------------------------------------------------------------- fakes
class FakePoint(object):
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z


class FakeBox(object):
    def __init__(self):
        self.minPoint = FakePoint(0.0, 0.0, 0.0)
        self.maxPoint = FakePoint(2.0, 1.0, 0.5)


class FakePhysical(object):
    def __init__(self, mass):
        self.mass = mass


class FakeBody(object):
    def __init__(self, volume, mass):
        self.volume = volume
        self.physicalProperties = FakePhysical(mass)


class FakeCollection(list):
    @property
    def count(self):
        return len(self)

    def item(self, index):
        return self[index]

    def itemByName(self, name):
        for entry in self:
            if entry.name == name:
                return entry
        return None


class FakeParameter(object):
    def __init__(self, name, expression, value, unit, comment=''):
        self.name = name
        self.expression = expression
        self.value = value
        self.unit = unit
        self.comment = comment


class FakeOptions(object):
    def __init__(self, executor, args):
        self.executor = executor
        self.args = args
        self.meshRefinement = None


class FakeExportManager(object):
    def __init__(self, workdir):
        self.workdir = workdir
        self.calls = []

    def _options(self, kind, path):
        self.calls.append((kind, path))
        return FakeOptions(self, (kind, path))

    def createSTEPExportOptions(self, path):
        return self._options('step', path)

    def createSTLExportOptions(self, component, path):
        return self._options('stl', path)

    def createC3MFExportOptions(self, component, path):
        return self._options('3mf', path)

    def createOBJExportOptions(self, component, path):
        return self._options('obj', path)

    def createFusionArchiveExportOptions(self, path):
        return self._options('f3d', path)

    def execute(self, options):
        kind, path = options.args
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write('{} export\n'.format(kind))
        return True


class FakeUnitsManager(object):
    defaultLengthUnits = 'mm'


class FakeComponent(object):
    def __init__(self, bodies):
        self.bodies = FakeCollection(bodies)
        self.boundingBox = FakeBox()


class FakeDesignProduct(object):
    def __init__(self, workdir, bodies, parameters):
        self.unitsManager = FakeUnitsManager()
        self.designType = 'direct'
        self.rootComponent = FakeComponent(bodies)
        self.allParameters = parameters
        self.exportManager = FakeExportManager(workdir)


class FakeViewport(object):
    def saveAsImageFile(self, path, width, height):
        with open(path, 'wb') as handle:
            handle.write(b'\x89PNG\r\n\x1a\n' + b'0' * 16)
        return True


class FakeDocument(object):
    def __init__(self, name):
        self.name = name
        self.isModified = False
        self.dataFile = None


class FakeDocuments(object):
    def __init__(self):
        self.items = [FakeDocument('cube (fake)')]
        self.count = len(self.items)

    def item(self, index):
        return self.items[index]

    def open(self, *args, **kwargs):
        raise TypeError('open() takes a DataFile')


class FakeApp(object):
    def __init__(self, workdir, bodies, parameters):
        self.version = '2706.1.17'
        self.activeDocument = FakeDocument('cube (fake)')
        self.activeProduct = FakeDesignProduct(workdir, bodies, parameters)
        self.activeViewport = FakeViewport()
        self.documents = FakeDocuments()


# ------------------------------------------------------------------ run
def main():
    passed = []
    failed = []

    def check(name, condition, detail=''):
        if condition:
            passed.append(name)
            print('PASS  ' + name)
        else:
            failed.append(name)
            print('FAIL  {0} {1}'.format(name, detail))

    # The DSH sandbox denies mkdir inside the OS temp directory, so scratch
    # files stay inside the workspace.
    tmp = os.path.join(HERE, '..', 'work', '插件逻辑自测')
    shutil.rmtree(tmp, ignore_errors=True)
    adsk_dir = os.path.join(tmp, 'adsk')
    os.makedirs(adsk_dir)
    with open(os.path.join(adsk_dir, '__init__.py'), 'w', encoding='utf-8') as handle:
        handle.write(STUB_INIT)
    with open(os.path.join(adsk_dir, 'core.py'), 'w', encoding='utf-8') as handle:
        handle.write(STUB_CORE)
    with open(os.path.join(adsk_dir, 'fusion.py'), 'w', encoding='utf-8') as handle:
        handle.write(STUB_FUSION)

    os.environ['SHOPFLOOR_MAILBOX'] = os.path.join(tmp, 'mailbox')
    sys.path.insert(0, tmp)

    spec = importlib.util.spec_from_file_location('ShopFloor_under_test', ADDIN)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception:
        traceback.print_exc()
        print('\nFAIL  import ShopFloor.py against stubs')
        return 1

    check('module imports against stubs', hasattr(module, 'OPS'))
    check('event id is the verified form', module.EVENT_ID == 'com.lead.shopfloor.tick')

    # Keep the Add-in's own log out of the shipped source directory: this test
    # writes to the module's LOG_FILE, and a stray log there gets copied into
    # the Fusion AddIns folder by the installer.
    module.LOG_FILE = os.path.join(tmp, 'shopfloor-selftest.log')

    params = FakeCollection([
        FakeParameter('width', '20 mm', 2.0, 'mm'),
        FakeParameter('height', '10 mm', 1.0, 'mm'),
    ])
    bodies = [FakeBody(8.0, 0.0216), FakeBody(2.0, 0.0054)]
    app = FakeApp(tmp, bodies, params)

    # status
    status = module.op_status(app, {})
    check('status reports doc', status['doc'] == 'cube (fake)', json.dumps(status))
    check('status reports units', status['units'] == 'mm')
    check('status exposes python version', status['python'].startswith('3.'), status.get('python'))

    # list
    docs = module.op_list_documents(app, {})
    check('listDocuments returns rows', len(docs['documents']) == 1)

    # open: local path is unsupported on this build
    try:
        module.op_open(app, {'path': ADDIN})
        check('open rejects local path', False, 'no exception')
    except module.OpError as error:
        check('open reports E_UNSUPPORTED', error.code == 'E_UNSUPPORTED', error.code)

    # measure bbox: 2 x 1 x 0.5 cm -> 20 x 10 x 5 mm
    bbox = module.op_measure(app, {'target': 'bbox'})
    check('bbox converts cm to mm', bbox['size'] == [20.0, 10.0, 5.0], json.dumps(bbox))
    check('bbox value is the longest edge', bbox['value'] == 20.0)

    volume = module.op_measure(app, {'target': 'volume'})
    check('volume sums bodies in cm^3', volume['value'] == 10.0, json.dumps(volume))

    mass = module.op_measure(app, {'target': 'mass'})
    check('mass sums bodies in kg', abs(mass['value'] - 0.027) < 1e-9, json.dumps(mass))

    # parameters
    listing = module.op_parameters(app, {'action': 'list'})
    check('parameters list', len(listing['parameters']) == 2)
    module.op_parameters(app, {'action': 'set', 'values': {'width': '25 mm'}})
    check('parameters set writes expression', params[0].expression == '25 mm', params[0].expression)
    try:
        module.op_parameters(app, {'action': 'set', 'values': {'missing': '1 mm'}})
        check('unknown parameter rejected', False, 'no exception')
    except module.OpError as error:
        check('unknown parameter rejected', error.code == 'E_PARAMETER_MISSING', error.code)

    # export: every format this build supports
    for target_format, expected_kind in [('step', 'step'), ('stl', 'stl'), ('3mf', '3mf'),
                                         ('obj', 'obj'), ('f3d', 'f3d')]:
        out = os.path.join(tmp, 'out', 'cube.' + target_format)
        result = module.op_export(app, {'format': target_format, 'path': out})
        kind = app.activeProduct.exportManager.calls[-1][0]
        check(
            'export ' + target_format,
            result['bytes'] > 0 and kind == expected_kind and os.path.isfile(out),
            json.dumps(result) + ' kind=' + kind,
        )

    try:
        module.op_export(app, {'format': 'dwg', 'path': os.path.join(tmp, 'x.dwg')})
        check('unsupported format rejected', False, 'no exception')
    except module.OpError as error:
        check('unsupported format rejected', error.code == 'E_UNSUPPORTED', error.code)

    # screenshot
    shot = module.op_screenshot(app, {'path': os.path.join(tmp, 'out', 'shot.png'), 'width': 320})
    check('screenshot writes a file', shot['bytes'] > 8 and shot['width'] == 320, json.dumps(shot))

    # response envelope handling
    class RunnerStub(object):
        def take_pending(self):
            return [{'id': 'abc', 'op': 'measure', 'args': {'target': 'volume'}},
                    {'id': 'def', 'op': 'nope', 'args': {}}]

    module._state['app'] = app
    module._state['runner'] = RunnerStub()
    module.handle_tick()
    responses_dir = os.path.join(os.environ['SHOPFLOOR_MAILBOX'], 'responses')
    files = sorted(os.listdir(responses_dir))
    payloads = []
    for name in files:
        with open(os.path.join(responses_dir, name), 'r', encoding='utf-8') as handle:
            payloads.append(json.load(handle))
    by_id = {payload['id']: payload for payload in payloads}
    check('ok response is written', by_id.get('abc', {}).get('ok') is True, json.dumps(by_id.get('abc')))
    check('unknown op maps to E_UNSUPPORTED',
          by_id.get('def', {}).get('error', {}).get('code') == 'E_UNSUPPORTED',
          json.dumps(by_id.get('def')))
    check('heartbeat is written', os.path.isfile(os.path.join(os.environ['SHOPFLOOR_MAILBOX'], 'heartbeat.json')))

    print('\n{0} passed, {1} failed'.format(len(passed), len(failed)))
    return 0 if not failed else 1


if __name__ == '__main__':
    sys.exit(main())
