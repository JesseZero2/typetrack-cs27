# TypeTrack CS-27 - Codex, for Jesse: reviewed merge and production driver regressions.
import hashlib
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from app import create_app
from config import Config, normalize_database_url
from extensions import db
from tests.frontend_runtime import FrontendRuntime

ROOT = Path(__file__).resolve().parents[1]


class TestMergedTyping(unittest.TestCase):
    def setUp(self):
        self.js = FrontendRuntime()

    def tearDown(self):
        self.js.close()

    def setup_arena(self, mode='practice', offset=-1000):
        self.js.eval("""for(const id of ['typing-input','submit-attempt','cancel-attempt','typing-status','target','character-count','typing-progress','timer','test-difficulty'])get('#'+id);
        let clock=Date.parse('2026-12-12T00:00:00Z');Date.now=()=>clock;let timer;
        globalThis.__testSetInterval=fn=>{timer=fn;return 1;};
        """)
        self.js.eval("sessionStorage.setItem('tt.active.7',JSON.stringify({id:7,target_text:'abc',mode:"
                     + json.dumps(mode) + ",difficulty:'beginner',started_at:new Date(clock+"
                     + str(offset) + ").toISOString(),deadline_at:new Date(clock+"
                     + str(offset + 60000) + ").toISOString(),serverClockMs:clock,clientClockMs:clock}));")
        self.js.load('typing.js')

    def test_confirmation_cancel_creates_no_attempt_and_accept_starts_once(self):
        self.js.eval("""for(const id of ['practice-form','passage-field','practice-text','practice-class','class-hint','mode-notice','form-message'])get('#'+id);
        const form=get('#practice-form');form.elements={mode:{},text_id:{},class_id:{},duration_seconds:{}};
        form.values={mode:'practice',difficulty:'beginner',duration_seconds:'30',text_id:'5',class_id:'2'};
        let accept=false,posts=0,promptText='',destination='';window.confirm=text=>{promptText=text;return accept};location.assign=url=>destination=url;
        fetchImpl=async(url,options)=>{
          if(url==='/api/auth/csrf')return response({csrf_token:'fixture'});
          if(options.method==='POST'){posts++;return response({id:7,target_text:'abc',mode:'practice',started_at:'2026-12-12T00:00:00Z',deadline_at:'2026-12-12T00:00:30Z',server_now:'2026-12-12T00:00:00Z'},201);}
          return response({items:[],total:0,page:1,per_page:100});
        };
        """)
        self.js.load('main.js')
        result = self.js.run("""await __mods['main.js'].practice();await form.emit('submit');const cancelled=posts;
        accept=true;await form.emit('submit');return JSON.stringify({cancelled,posts,promptText,destination});""")
        self.assertEqual((result['cancelled'], result['posts']), (0, 1))
        self.assertIn('server creates your attempt', result['promptText'])
        self.assertEqual(result['destination'], '/typing-test/7')

    def test_ranked_backspace_restriction_and_no_early_submission(self):
        self.setup_arena('ranked')
        result = self.js.run("""__mods['typing.js'].initTyping();for(const key of ['a','x','Backspace','b','c','z'])await get('#typing-input').emit('keydown',{key});
        await window.emit('pagehide');return JSON.stringify({events:JSON.parse(sessionStorage.getItem('tt.active.7.events')),value:get('#typing-input').value,disabled:get('#submit-attempt').disabled});""")
        self.assertEqual(result['value'], 'axb')
        self.assertTrue(result['disabled'])
        self.assertEqual([e['seq'] for e in result['events']], [1, 2, 3])
        self.assertTrue(all(e['type'] == 'char' for e in result['events']))
        self.assertFalse(any(e.get('char') == 'z' for e in result['events']))

    def test_paste_mobile_shortcuts_and_automatic_correction(self):
        self.setup_arena()
        result = self.js.run("""__mods['typing.js'].initTyping();const input=get('#typing-input');let blocked=0;
        for(const event of ['paste','drop','cut'])await input.emit(event,{preventDefault(){blocked++}});
        for(const e of [{key:'v',ctrlKey:true},{key:'x',isComposing:true},{key:'é'},{key:'Enter'}])await input.emit('keydown',e);
        for(const e of [{inputType:'insertFromPaste',data:'abc'},{inputType:'insertReplacementText',data:'abc'},{inputType:'insertText',data:'ab'},{inputType:'insertText',data:'a'},{inputType:'deleteContentBackward'},{inputType:'insertText',data:'b'}])await input.emit('beforeinput',e);
        await window.emit('pagehide');return JSON.stringify({blocked,value:input.value,events:JSON.parse(sessionStorage.getItem('tt.active.7.events')),autocomplete:input.autocomplete,autocorrect:input.autocorrect,spellcheck:input.spellcheck});""")
        self.assertEqual(result['blocked'], 3)
        self.assertEqual(result['value'], 'ab')
        self.assertEqual([e['type'] for e in result['events']], ['char', 'char'])
        self.assertEqual((result['autocomplete'], result['autocorrect'], result['spellcheck']), ('off', 'off', False))

    def test_deadline_auto_submission_is_once_and_contains_only_events(self):
        self.setup_arena('ranked')
        result = self.js.run("""let writes=0,resolveWrite,payload,method;const destinations=[];location.assign=x=>destinations.push(x);
        fetchImpl=async(url,options)=>{if(url==='/api/auth/csrf')return response({csrf_token:'fixture'});writes++;payload=JSON.parse(options.body);method=options.method;return new Promise(resolve=>resolveWrite=resolve)};
        __mods['typing.js'].initTyping();await get('#typing-input').emit('keydown',{key:'a'});clock+=59000;timer();timer();
        for(let i=0;i<30&&!resolveWrite;i++)await Promise.resolve();if(!resolveWrite)throw Error('No deadline submission');
        await get('#submit-attempt').emit('click');resolveWrite(response({status:'completed'}));for(let i=0;i<30;i++)await Promise.resolve();timer();
        return JSON.stringify({writes,payload,method,destinations,disabled:get('#typing-input').disabled});""")
        self.assertEqual(result['writes'], 1)
        self.assertEqual(result['method'], 'PUT')
        self.assertEqual(list(result['payload']), ['events'])
        self.assertEqual(result['destinations'], ['/results/7'])
        self.assertTrue(result['disabled'])

    def test_failed_response_recovers_stored_result_without_replaying_write(self):
        self.setup_arena()
        result = self.js.run("""let writes=0,reads=0,destination;location.assign=x=>destination=x;
        fetchImpl=async(url,options)=>{if(url==='/api/auth/csrf')return response({csrf_token:'fixture'});if(options.method==='PUT'){writes++;throw Error('Lost response')};reads++;return response({status:'completed',wpm:1})};
        __mods['typing.js'].initTyping();for(const key of ['a','b','c'])await get('#typing-input').emit('keydown',{key});await get('#submit-attempt').emit('click');
        return JSON.stringify({writes,reads,destination,saved:sessionStorage.getItem('tt.active.7')});""")
        self.assertEqual((result['writes'], result['reads']), (1, 1))
        self.assertEqual(result['destination'], '/results/7')
        self.assertIsNone(result['saved'])

    def test_expired_session_cannot_capture_keys(self):
        self.setup_arena(offset=-70000)
        result = self.js.run("""__mods['typing.js'].initTyping();await get('#typing-input').emit('keydown',{key:'a'});await window.emit('pagehide');
        return JSON.stringify({disabled:get('#typing-input').disabled,submit:get('#submit-attempt').disabled,events:sessionStorage.getItem('tt.active.7.events')});""")
        self.assertTrue(result['disabled'])
        self.assertTrue(result['submit'])
        self.assertIsNone(result['events'])

    def test_missing_session_stays_disabled_and_offers_stored_result(self):
        self.setup_arena()
        self.js.eval("sessionStorage.removeItem('tt.active.7');__mods['typing.js'].initTyping();")
        self.assertTrue(self.js.eval("get('#typing-input').disabled"))
        self.assertTrue(self.js.eval("get('#submit-attempt').disabled"))
        self.assertIn('No active attempt', self.js.eval("get('#typing-status').textContent"))
        self.assertEqual(self.js.eval("get('#typing-status').children[0].href"), '/results/7')

    def test_new_keycap_texture_is_not_darkened_by_existing_keyboard_script(self):
        self.js.eval("""const colors=[];const keyboard=get('#keyboard-model');keyboard.loaded=true;keyboard.model={materials:[{name:'Keycaps',pbrMetallicRoughness:{setBaseColorFactor:v=>colors.push(v),setMetallicFactor(){},setRoughnessFactor(){}}}]};""")
        self.js.load('keyboard.js')
        self.assertEqual(self.js.json('colors'), ['#ffffff'])


class TestPostgresConfiguration(unittest.TestCase):
    def test_aliases_select_installed_driver_without_connecting(self):
        for scheme in ('postgres', 'postgresql', 'postgresql+psycopg'):
            with self.subTest(scheme=scheme):
                value = normalize_database_url(scheme + '://fixture:fake%40value@localhost:5432/typetrack_test_driver?sslmode=require', production=True)
                url = make_url(value)
                self.assertEqual(url.drivername, 'postgresql+psycopg')
                self.assertEqual(url.password, 'fake@value')
                self.assertEqual(url.query['sslmode'], 'require')
                engine = create_engine(url)
                self.assertEqual(engine.dialect.driver, 'psycopg')
                engine.dispose()

    def test_invalid_production_configuration_fails_without_url_disclosure(self):
        for value in ('', 'sqlite:///private.db', 'not a URL', 'postgresql+psycopg2://private:fake@localhost/test',
                      'postgresql://private:fake@localhost', 'postgresql://private:fake@localhost:bad/test',
                      'postgresql://private:fake@localhost:0/test', 'postgresql://private:fake@localhost:70000/test'):
            with self.subTest(case=value.split(':')[0]):
                with self.assertRaises(RuntimeError) as raised:
                    normalize_database_url(value, production=True)
                self.assertNotIn('private', str(raised.exception))
                self.assertNotIn('fake', str(raised.exception))

    def test_secure_cookies_and_development_default_preserved(self):
        with patch.dict(os.environ, {'APP_ENV':'production', 'DATABASE_URL':'postgresql://fixture:fake@localhost/typetrack_test_config'}, clear=True):
            settings = Config.load_settings()
            self.assertTrue(settings['SESSION_COOKIE_SECURE'])
            self.assertEqual(make_url(settings['SQLALCHEMY_DATABASE_URI']).drivername, 'postgresql+psycopg')
        self.assertEqual(normalize_database_url(None), 'sqlite:///typing_trainer.db')

    def test_migrations_compile_for_postgres_offline_only(self):
        env = {**os.environ, 'PYTHON_DOTENV_DISABLED':'1', 'APP_ENV':'production',
               'DATABASE_URL':'postgresql+psycopg://fixture:fake@localhost/typetrack_test_compile',
               'SECRET_KEY':'test-only-secret', 'PYTHONIOENCODING':'utf-8'}
        result = subprocess.run([sys.executable, '-B', '-m', 'flask', '--app', 'app:create_app', 'db', 'upgrade', '--sql'],
                                cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf-8', timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('CREATE TABLE typing_attempts', result.stdout)
        self.assertIn('TIMESTAMP WITH TIME ZONE', result.stdout)
        self.assertIn('NUMERIC(10, 4)', result.stdout)
        self.assertNotIn('PRAGMA', result.stdout)

    def test_postgres_runtime_runner_requires_separate_explicit_disposable_target(self):
        from tests.postgres_runtime import disposable_postgres_url
        for environment in ({}, {'DATABASE_URL':'postgresql://fixture:fake@localhost/production'},
                            {'TYPETRACK_TEST_POSTGRES_URL':'postgresql://fixture:fake@localhost/production',
                             'TYPETRACK_TEST_POSTGRES_DISPOSABLE':'YES','TYPETRACK_TEST_DATABASE_NAME':'production'}):
            with self.assertRaises(RuntimeError):
                disposable_postgres_url(environment)
        result = disposable_postgres_url({'TYPETRACK_TEST_POSTGRES_URL':'postgresql://fixture:fake@localhost/typetrack_test_runtime',
                                         'TYPETRACK_TEST_POSTGRES_DISPOSABLE':'YES',
                                         'TYPETRACK_TEST_DATABASE_NAME':'typetrack_test_runtime'})
        self.assertEqual(make_url(result).drivername, 'postgresql+psycopg')


class TestMergedAssets(unittest.TestCase):
    def setUp(self):
        self.app = create_app({'TESTING':True, 'SECRET_KEY':'test-only-secret', 'SQLALCHEMY_DATABASE_URI':'sqlite:///:memory:'})
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()

    def test_jinja_pages_and_required_navigation_render(self):
        for path in ('/', '/login', '/register', '/student/dashboard', '/practice', '/typing-test/7',
                     '/results/7', '/progress', '/leaderboard', '/instructor/dashboard', '/instructor/classes',
                     '/instructor/practice-texts', '/pipeline', '/architecture', '/compare'):
            with self.subTest(path=path), self.client.get(path) as response:
                self.assertEqual(response.status_code, 200)
        with self.client.get('/pipeline') as response:
            page = response.get_data(as_text=True)
        for text in ('Pipeline / Diagnostics', '/architecture', '/compare', 'dictionary-title', 'maxlength="64"'):
            self.assertIn(text, page)

    def test_logo_model_texture_and_relative_buffers_are_served(self):
        model = json.loads((ROOT / 'typetrack_ui/static/models/keyboard-textured.gltf').read_text(encoding='utf-8-sig'))
        paths = ['images/track-logo.png', 'models/keyboard-textured.gltf']
        paths += ['models/' + unquote(resource['uri']) for key in ('images','buffers') for resource in model.get(key, [])]
        for path in paths:
            with self.subTest(asset=path), self.client.get('/typetrack-assets/' + path) as response:
                self.assertEqual(response.status_code, 200)
                self.assertGreater(len(response.data), 0)
                if path.endswith('.png'):
                    self.assertTrue(response.data.startswith(b'\x89PNG\r\n\x1a\n'))
        with self.client.get('/') as response:
            page = response.get_data(as_text=True)
        self.assertIn('models/keyboard-textured.gltf', page)
        self.assertIn('images/track-logo.png', page)
        self.assertIn('TYPE<span>//</span>TRACK', page)

    def test_generated_assets_preserve_jakes_git_content(self):
        for name in ('images/track-logo.png', 'models/keyboard-textured.gltf', 'models/cherrynavy_uv.png'):
            path = 'typetrack_ui/static/' + name
            expected = subprocess.check_output(['git', 'show', 'c606583:' + path], cwd=ROOT)
            actual = (ROOT / path).read_bytes()
            if name.endswith('.gltf'):
                # Git's existing Windows checkout policy changes LF to CRLF.
                actual = actual.replace(b'\r\n', b'\n')
            self.assertEqual(hashlib.sha256(actual).digest(), hashlib.sha256(expected).digest())


if __name__ == '__main__':
    unittest.main()
