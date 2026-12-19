# TypeTrack - CS-27
# Developer: Codex, for Jesse
# Activity: Isolated frontend contract and JavaScript regressions

import json
import unittest

from extensions import db
from models import User, ClassMembership
from tests.analytics_helpers import AnalyticsTestCase
from tests.frontend_runtime import FrontendRuntime, JS


class TestFrontendContracts(AnalyticsTestCase):
    def test_homepage_uses_real_keyboard_module(self):
        response = self.client.get('/')
        html = response.get_data(as_text=True)
        self.assertIn('type="module" src="/typetrack-assets/js/keyboard.js"', html)
        self.assertNotIn("type = 'module'", html)
        with self.client.get('/typetrack-assets/js/keyboard.js') as asset:
            self.assertEqual(asset.status_code, 200)

    def test_benchmark_metadata_and_protection(self):
        self.login('instructor')
        result = self.client.get('/api/practice-texts?mode=ranked').get_json()
        self.assertEqual(len(result['items']), 3)
        for item in result['items']:
            self.assertEqual(item['benchmark_revision'], 1)
            self.assertEqual(item['benchmark_key'], 'cs27-' + item['difficulty'])
            detail = self.client.get('/api/practice-texts/' + str(item['id'])).get_json()
            self.assertEqual(detail['benchmark_key'], item['benchmark_key'])
        token = self.client.get('/api/auth/csrf').get_json()['csrf_token']
        response = self.client.put(
            '/api/practice-texts/' + str(self.benchmarks['beginner']),
            json={'title': 'Changed'}, headers={'X-CSRFToken': token}
        )
        self.assertEqual(response.status_code, 409)

    def test_roster_demo_metadata_and_second_page(self):
        with self.app.app_context():
            for number in range(21):
                student = User(full_name=f'Fixture {number}', email=f'fixture{number}@example.com',
                               password_hash=self.password_hash, role='student', is_demo=True)
                db.session.add(student)
                db.session.flush()
                db.session.add(ClassMembership(class_id=self.class_id, student_id=student.id))
            db.session.commit()
        self.login('instructor')
        result = self.client.get(self.url('members') + '?page=2').get_json()
        self.assertEqual(result['total'], 22)
        self.assertEqual(len(result['items']), 2)
        for item in result['items']:
            self.assertEqual(set(item), {'student_id', 'full_name', 'is_demo'})
            self.assertTrue(item['is_demo'])


class TestFrontendJavaScript(unittest.TestCase):
    """Python assertions over real frontend modules in embedded V8, not a browser."""

    def setUp(self):
        self.js = FrontendRuntime()

    def tearDown(self):
        self.js.close()

    def test_javascript_syntax(self):
        for path in sorted(JS.glob('*.js')):
            with self.subTest(module=path.name):
                source = self.js.source(path.name, dependencies=False)
                self.js.eval('new Function(' + json.dumps(source) + ')')

    def test_complete_paginated_lists(self):
        self.js.load('api.js')
        result = self.js.run("""
        const calls=[];fetchImpl=async url=>{calls.push(url);const p=new URL(url).searchParams;return response(p.get('page')==='1'?{items:[{id:1},{id:2}],page:1,per_page:2,total:3}:{items:[{id:2},{id:3}],page:2,per_page:2,total:3});};
        const list=await __mods['api.js'].listAll('/api/classes');
        fetchImpl=async()=>response({items:[],total:1,page:1,per_page:100});let error;
        try{await __mods['api.js'].listAll('/api/classes');}catch(e){error=e.code;}
        return JSON.stringify({ids:list.map(x=>x.id),calls,error});
        """)
        self.assertEqual(result['ids'], [1, 2, 3])
        self.assertEqual(len(result['calls']), 2)
        self.assertTrue(all('per_page=100' in call for call in result['calls']))
        self.assertEqual(result['error'], 'incomplete_list')

    def test_csrf_and_session_errors_never_replay_writes(self):
        self.js.load('api.js')
        result = self.js.run("""
        let posts=0,tokens=0,expired=0;const credentials=[];window.addEventListener('tt:session-expired',()=>expired++);
        fetchImpl=async(url,opt)=>{credentials.push(opt.credentials);if(url==='/api/auth/csrf'){tokens++;return response({csrf_token:'fixture'});}if(opt.method==='POST'){posts++;return posts===1?response({error:'Expired token',code:'csrf_invalid'},400):response({ok:true});}return response({error:'Login required',code:'authentication_required'},401);};
        const api=__mods['api.js'];let error;try{await api.request('/api/write',{method:'POST',body:{title:'x'}});}catch(e){error=e.code;}const afterFailure=posts;
        await api.request('/api/write',{method:'POST',body:{title:'x'}});
        for(const call of [()=>api.request('/api/private'),()=>api.csvResponse('/api/report.csv')]){try{await call();}catch{}}
        fetchImpl=async()=>{throw new TypeError('Failed to fetch');};let network;try{await api.request('/api/private');}catch(e){network=e.message;}
        return JSON.stringify({posts,tokens,expired,error,afterFailure,credentials,network});
        """)
        self.assertEqual(result['afterFailure'], 1)
        self.assertEqual((result['posts'], result['tokens'], result['expired']), (2, 2, 2))
        self.assertEqual(result['error'], 'csrf_invalid')
        self.assertEqual(set(result['credentials']), {'same-origin'})
        self.assertIn('Check your connection', result['network'])

    def test_results_and_pipeline_contracts(self):
        self.js.eval("for(const id of ['result-metrics','result-state','result-errors','pipeline-metrics','pipeline-stages','pipeline-status','pipeline-times','pipeline-error','refresh-pipeline'])get('#'+id);")
        self.js.load('main.js')
        result = self.js.run("""
        fetchImpl=async url=>response(url.includes('/attempts/')?{id:7,status:'completed',mode:'ranked',rank_eligible:true,wpm:40.1234,accuracy:90.1256,errors:[{expected_char:' ',actual_char:'x',error_count:7}]}:{id:9,origin:'web',status:'done',started_at:'2026-12-11T00:00:00Z',finished_at:'2026-12-11T00:00:01Z',stages:[{ordinal:1,stage:'acquire',status:'done',records_in:12,records_out:9,error_count:1,runtime_ms:4,message:'Actual stage detail'}]});
        await __mods['main.js'].results();await __mods['main.js'].pipeline();
        return JSON.stringify({errors:get('#result-errors').textContent,metrics:get('#result-metrics').textContent,pipeline:get('#pipeline-stages').textContent,times:get('#pipeline-times').textContent});
        """)
        self.assertIn('Space (U+0020)x7', result['errors'])
        self.assertIn('40.1', result['metrics'])
        self.assertIn('90.13', result['metrics'])
        self.assertIn('Eligible', result['metrics'])
        for value in ['Input: 12', 'Output: 9', 'Processing errors: 1', '4 ms', 'Actual stage detail']:
            self.assertIn(value, result['pipeline'])
        self.assertIn('PHT (UTC+08:00)', result['times'])

    def test_latest_progress_filter_wins(self):
        self.js.eval("for(const id of ['progress-filter','progress-metrics','previous-page','next-page','history','page-number','chart-wpm','chart-accuracy','chart-errors','global-notice'])get('#'+id);get('#progress-filter').values={difficulty:'beginner'};")
        self.js.load('main.js')
        result = self.js.run("""
        let oldResolve;fetchImpl=url=>new URL(url).searchParams.get('difficulty')==='beginner'?new Promise(resolve=>oldResolve=resolve):Promise.resolve(response({summary:{best_wpm:20,total_attempts:1},history:[],pagination:{has_next:false}}));
        const pending=__mods['main.js'].progress();get('#progress-filter').values={difficulty:'advanced'};await get('#progress-filter').emit('submit');
        oldResolve(response({summary:{best_wpm:999,total_attempts:1},history:[],pagination:{has_next:true}}));await pending;
        return JSON.stringify({text:get('#progress-metrics').textContent,disabled:get('#next-page').disabled});
        """)
        self.assertIn('20.0', result['text'])
        self.assertNotIn('999', result['text'])
        self.assertTrue(result['disabled'])

    def test_paginated_class_roster_and_passage_consumers(self):
        self.js.eval("for(const id of ['owned-class','report-filter','report-prev','report-next','attempts-table','report-page','class-rank-table','class-rank-difficulty','class-code','copy-code','export-report','report-student','members-table','create-class','cancel-edit','passage-form','owned-passages','benchmarks','passage-heading'])get('#'+id);get('#class-rank-difficulty').value='beginner';")
        self.js.load('main.js')
        result = self.js.run("""
        const calls=[];fetchImpl=async url=>{calls.push(url);const u=new URL(url),page=Number(u.searchParams.get('page')??1);let items;
        if(u.pathname==='/api/classes')items=[{id:1,class_name:'One'},{id:2,class_name:'Two'},{id:3,class_name:'Three'}];
        else if(u.pathname.endsWith('/members'))items=[{student_id:1,full_name:'Member One'},{student_id:2,full_name:'Member Two'},{student_id:3,full_name:'Member Three',is_demo:true}];
        else if(u.pathname==='/api/practice-texts')items=u.searchParams.get('mode')==='ranked'?[{id:9,title:'Benchmark',benchmark_key:'cs27-beginner',benchmark_revision:2,is_benchmark:true}]:[{id:1,title:'Passage One'},{id:2,title:'Passage Two'},{id:3,title:'Passage Three'}];
        else if(u.pathname.endsWith('/attempts'))return response({attempts:[],pagination:{has_next:false}});
        else if(u.pathname.endsWith('/leaderboard'))return response({leaderboard:[]});else throw new Error(url);
        return response({items:items.slice((page-1)*2,page*2),total:items.length,page,per_page:2});};
        await __mods['main.js'].classManagement();await __mods['main.js'].passages();
        return JSON.stringify({classes:get('#owned-class').options.length,students:get('#report-student').options.length,members:get('#members-table').textContent,passages:get('#owned-passages').textContent,benchmarks:get('#benchmarks').textContent,calls});
        """)
        self.assertEqual((result['classes'], result['students']), (4, 4))
        self.assertIn('Member Three [Demo]', result['members'])
        self.assertIn('Passage Three', result['passages'])
        self.assertIn('cs27-beginner2Read-only', result['benchmarks'])
        self.assertTrue(any('page=2' in call for call in result['calls']))

    def test_accessible_empty_and_expired_states(self):
        self.js.eval("for(const id of ['metrics','chart','error'])get('#'+id);")
        self.js.load('dom.js')
        result = self.js.run("""
        const dom=__mods['dom.js'];dom.metrics('#metrics',[['Unavailable',null,'WPM'],['Measured zero',0,'WPM']]);dom.report('#error',{code:'authentication_required'});dom.chart('#chart','/api/me/charts/errors.png');const img=get('#chart').children[0],alt=img.alt;await img.emit('error');
        return JSON.stringify({metrics:get('#metrics').textContent,error:get('#error').textContent,href:get('#error').children[0].href,alt,chart:get('#chart').textContent});
        """)
        self.assertIn('Unavailable—WPMMeasured zero0.0WPM', result['metrics'])
        self.assertIn('Sign in to continue', result['error'])
        self.assertEqual(result['href'], '/login')
        self.assertIn('Incorrect keystrokes', result['alt'])
        self.assertIn('Chart unavailable', result['chart'])

    def test_keyboard_loaded_before_module(self):
        self.js.eval("const colors=[];const keyboard=get('#keyboard-model');keyboard.loaded=true;keyboard.model={materials:[{name:'escape',pbrMetallicRoughness:{setBaseColorFactor:v=>colors.push(v),setMetallicFactor(){},setRoughnessFactor(){}}}]};")
        self.js.load('keyboard.js')
        self.assertEqual(self.js.json('colors'), ['#ff4655'])
        self.assertEqual(self.js.eval('keyboard.listeners.load.length'), 1)

    def typing_setup(self):
        self.js.eval("for(const id of ['typing-input','submit-attempt','cancel-attempt','typing-status','target','character-count','typing-progress','timer','test-difficulty'])get('#'+id);const now=Date.now();window.confirm=()=>true;sessionStorage.setItem('tt.active.7',JSON.stringify({id:7,target_text:'abc',started_at:new Date(now-1000).toISOString(),deadline_at:new Date(now+60000).toISOString(),serverClockMs:now,clientClockMs:now,mode:'practice',difficulty:'beginner'}));")
        self.js.load('typing.js')

    def dictionary_setup(self):
        self.js.eval("for(const id of ['dictionary-form','dictionary-output','dictionary-dialog'])get('#'+id);")
        self.js.eval("""
        const spoken=[];const synth={cancelled:0,last:null,
          getVoices(){return [{name:'English US',lang:'en-US',localService:true},{name:'French',lang:'fr-FR',localService:true}];},
          cancel(){this.cancelled++;},
          speak(u){this.last=u;spoken.push({text:u.text,lang:u.lang,rate:u.rate,voice:u.voice?.name??null});}};
        window.speechSynthesis=synth;
        window.SpeechSynthesisUtterance=function(text){this.text=text;};
        fetchImpl=async url=>{
          if(url==='/api/auth/csrf')return response({csrf_token:'fixture'});
          if(url==='/api/dictionary/hello')return response({word:'hello',phonetic:'/həˈləʊ/',definitions:[{part_of_speech:'noun',definition:'A greeting.'}],source:'Free Dictionary API',cached:false,stale:false});
          throw Error('Unexpected '+url);
        };
        """)
        self.js.load('main.js')

    def test_dictionary_pronunciation_uses_english_voice_and_cancels(self):
        self.dictionary_setup()
        result = self.js.run("""
        get('#dictionary-form').values={word:'hello'};
        await get('#dictionary-form').emit('submit');
        const out=get('#dictionary-output');const row=out.children[0];const button=row.children[1];const status=out.children[2];
        const initial={word:row.children[0].textContent,button:button.textContent,disabled:button.disabled,status:status.textContent,defs:out.textContent};
        await button.emit('click');
        const utterance=synth.last;
        const afterClick={count:spoken.length,text:utterance.text,lang:utterance.lang,rate:utterance.rate,voice:utterance.voice?.name??null,cancelled:synth.cancelled,status:status.textContent};
        utterance.onstart();const speaking=status.textContent;utterance.onend();const finished=status.textContent;
        const beforeClose=status.textContent;
        await get('#dictionary-dialog').emit('close');
        utterance.onstart();const afterClose={status:status.textContent,cancelled:synth.cancelled};
        return JSON.stringify({initial,afterClick,speaking,finished,beforeClose,afterClose});
        """)
        self.assertEqual(result['initial']['word'], 'hello')
        self.assertEqual(result['initial']['button'], '◇ Pronounce')
        self.assertFalse(result['initial']['disabled'])
        self.assertEqual(result['initial']['status'], '')
        self.assertIn('A greeting.', result['initial']['defs'])
        self.assertEqual(result['afterClick']['count'], 1)
        self.assertEqual(result['afterClick']['text'], 'hello')
        self.assertEqual(result['afterClick']['lang'], 'en-US')
        self.assertEqual(result['afterClick']['rate'], 0.9)
        self.assertEqual(result['afterClick']['voice'], 'English US')
        self.assertEqual(result['afterClick']['cancelled'], 2)
        self.assertEqual(result['afterClick']['status'], 'Preparing pronunciation…')
        self.assertEqual(result['speaking'], 'Speaking “hello”…')
        self.assertEqual(result['finished'], 'Pronunciation finished.')
        self.assertEqual(result['beforeClose'], 'Pronunciation finished.')
        self.assertEqual(result['afterClose']['status'], 'Pronunciation finished.')
        self.assertEqual(result['afterClose']['cancelled'], 3)

    def test_dictionary_speech_button_disabled_without_speech_support(self):
        self.js.eval("for(const id of ['dictionary-form','dictionary-output','dictionary-dialog'])get('#'+id);fetchImpl=async url=>{if(url==='/api/dictionary/hello')return response({word:'hello',phonetic:null,definitions:[{part_of_speech:'noun',definition:'A greeting.'}],source:'Free Dictionary API',cached:false,stale:false});throw Error('Unexpected '+url);};")
        self.js.load('main.js')
        result = self.js.run("""
        get('#dictionary-form').values={word:'hello'};
        await get('#dictionary-form').emit('submit');
        const out=get('#dictionary-output');const row=out.children[0];const button=row.children[1];const status=out.children[2];
        return JSON.stringify({disabled:button.disabled,status:status.textContent,heading:row.children[0].textContent});
        """)
        self.assertTrue(result['disabled'])
        self.assertIn('not supported', result['status'])
        self.assertEqual(result['heading'], 'hello')

    def test_target_limit_backspaces_and_sequence(self):
        self.typing_setup()
        result = self.js.run("""
        __mods['typing.js'].initTyping();for(const key of ['a','x','Backspace','b','c','z','Backspace','c'])await get('#typing-input').emit('keydown',{key});await window.emit('pagehide');return JSON.stringify({events:JSON.parse(sessionStorage.getItem('tt.active.7.events')),value:get('#typing-input').value,disabled:get('#submit-attempt').disabled});
        """)
        self.assertEqual([e['seq'] for e in result['events']], [1, 2, 3])
        self.assertEqual(result['value'], 'axb')
        self.assertFalse(result['disabled'])
        self.assertFalse(any(e.get('char') == 'z' for e in result['events']))
        self.assertEqual(sum(e['type'] == 'backspace' for e in result['events']), 0)

    def test_invalid_recovered_events_cannot_submit(self):
        self.typing_setup()
        result = self.js.run("""
        sessionStorage.setItem('tt.active.7.events',JSON.stringify(['a','b','c','x'].map((char,i)=>({seq:i+1,t_ms:i+1,type:'char',char}))));__mods['typing.js'].initTyping();const initial=get('#typing-status').textContent;let writes=0;fetchImpl=async url=>{if(url==='/api/auth/csrf')return response({csrf_token:'fixture'});writes++;return response({error:'Offline cancellation',code:'database_unavailable'},503);};await get('#cancel-attempt').emit('click');await get('#submit-attempt').emit('click');return JSON.stringify({initial,input:get('#typing-input').disabled,submit:get('#submit-attempt').disabled,writes});
        """)
        self.assertIn('Saved typing events could not be recovered', result['initial'])
        self.assertTrue(result['input'])
        self.assertTrue(result['submit'])
        self.assertEqual(result['writes'], 1)


if __name__ == '__main__':
    unittest.main()
