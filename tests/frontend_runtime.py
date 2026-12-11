# TypeTrack CS-27 - Codex, for Jesse: Python unittest's embedded frontend runtime.
# Loads actual repository ES module bodies with a named-import adapter; no Node.js.
import json
import re
from pathlib import Path

from py_mini_racer import MiniRacer

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / 'typetrack_ui/static/js'


class FrontendRuntime:
    def __init__(self):
        self.context = MiniRacer()
        self.loaded = set()
        self.context.eval((ROOT / 'tests/frontend_dom.js').read_text(encoding='utf-8'))

    def close(self):
        self.context.close()

    def source(self, name, *, dependencies=True):
        source = (JS / name).read_text(encoding='utf-8')
        exports = re.findall(r'export\s+(?:async\s+)?(?:function|class|const|let)\s+([\w$]+)', source)

        def imports(match):
            names, filename = match.groups()
            if dependencies:
                self.load(filename)
            return f'const {{{names}}}=__mods[{json.dumps(filename)}];'

        source = re.sub(r"import\s*\{([^}]+)\}\s*from\s*'\./([^']+)';", imports, source)

        def reexports(match):
            names, filename = match.groups()
            if dependencies:
                self.load(filename)
            exports.extend(x.strip() for x in names.split(','))
            return ''  # Currently re-exported names are already imported above.

        source = re.sub(r"export\s*\{([^}]+)\}\s*from\s*'\./([^']+)';", reexports, source)
        source = re.sub(r'\bexport\s+(?=(?:async\s+)?(?:function|class|const|let)\b)', '', source)
        if name == 'main.js':
            exports.extend(('results', 'pipeline', 'progress', 'classManagement', 'passages', 'instructor', 'practice'))
        return source + '\nreturn {' + ','.join(dict.fromkeys(exports)) + '};'

    def load(self, name):
        if name not in self.loaded:
            source = self.source(name)
            self.context.eval(f'__mods[{json.dumps(name)}]=(function(setTimeout,clearTimeout,setInterval,clearInterval){{\n{source}\n}})(()=>1,()=>{{}},globalThis.__testSetInterval??(()=>1),()=>{{}});')
            self.loaded.add(name)

    def eval(self, source):
        return self.context.eval(source)

    def json(self, expression):
        return json.loads(self.eval(f'JSON.stringify({expression})'))

    def run(self, source):
        result = self.eval('(async()=>{' + source + '})()').get(timeout=10)
        return json.loads(result) if isinstance(result, str) else result
