# TypeTrack CS-27 - Codex, for Jesse. Browser-facing race and notification regressions.
import asyncio
import json
import unittest

from extensions import db
from models import Classroom
from tests.analytics_helpers import AnalyticsTestCase
from tests.frontend_runtime import FrontendRuntime


CONTROLS = ['owned-class', 'report-filter', 'report-prev', 'report-next', 'attempts-table',
            'report-page', 'class-rank-table', 'class-rank-difficulty', 'class-code', 'copy-code',
            'export-report', 'report-student', 'members-table', 'create-class', 'connection',
            'global-notice', 'welcome', 'statistics-filter', 'statistics-class',
            'statistics-metrics', 'statistics-table']


class TestLeaderboardFrontend(unittest.TestCase):
    def setUp(self):
        self.js = FrontendRuntime()
        for control in CONTROLS:
            self.js.eval('get(' + json.dumps('#' + control) + ')')
        self.js.eval("get('#class-rank-difficulty').value='beginner';")
        self.js.load('main.js')

    def tearDown(self):
        self.js.close()

    def test_non_auth_errors_never_dispatch_signin(self):
        result = self.js.run("""
        let events=0;window.addEventListener('tt:session-expired',()=>events++);const observed=[];
        for(const [status,code] of [[400,'invalid_query'],[403,'forbidden'],[404,'class_not_found'],[409,'benchmark_ambiguous'],[503,'database_unavailable']]){
         fetchImpl=async()=>response({code,error:'Controlled failure'},status);
         try{await __mods['api.js'].request('/api/classes/1/leaderboard');}catch(e){observed.push([e.status,e.code]);}
        }return JSON.stringify({events,observed});
        """)
        self.assertEqual(result['events'], 0)
        self.assertEqual([x[0] for x in result['observed']], [400, 403, 404, 409, 503])

    def test_stale_class_unauthorized_response_does_not_change_new_selection(self):
        result = self.js.run("""
        let events=0,resolveOld;window.addEventListener('tt:session-expired',()=>events++);
        fetchImpl=async url=>{
          if(url.startsWith('/api/classes?'))return response({items:[{id:1,class_name:'Old'},{id:2,class_name:'New'}],total:2,page:1,per_page:100});
          if(url.includes('/members'))return response({items:[],total:0,page:1,per_page:100});
          if(url.includes('/attempts'))return response({attempts:[],pagination:{has_next:false}});
          if(url.includes('/1/leaderboard'))return new Promise(resolve=>resolveOld=resolve);
          return response({leaderboard:[{rank:1,full_name:'New winner',wpm:45,accuracy:98}]});
        };
        const pending=__mods['main.js'].classManagement();
        for(let i=0;i<30&&!resolveOld;i++)await Promise.resolve();
        if(!resolveOld)throw new Error('Initial leaderboard was not requested');
        get('#owned-class').value='2';await get('#owned-class').onchange();
        resolveOld(response({code:'authentication_required',error:'Old request unauthorized'},401));await pending;
        return JSON.stringify({events,selection:get('#owned-class').value,text:get('#class-rank-table').textContent});
        """)
        self.assertEqual(result['events'], 0)
        self.assertEqual(result['selection'], '2')
        self.assertIn('New winner', result['text'])

    def test_current_authentication_required_still_notifies(self):
        result = self.js.run("""
        let events=0;window.addEventListener('tt:session-expired',()=>events++);
        fetchImpl=async()=>response({code:'authentication_required',error:'Sign in required'},401);
        try{await __mods['api.js'].request('/api/classes/1/leaderboard');}catch{}
        return JSON.stringify(events);
        """)
        self.assertEqual(result, 1)

    def test_csv_superseded_authentication_and_non_401_never_notify(self):
        result = self.js.run("""
        let events=0;window.addEventListener('tt:session-expired',()=>events++);
        for(const status of [400,403,404,409,503,401]){
          fetchImpl=async()=>response({code:'authentication_required',error:'Controlled'},status);
          try{await __mods['api.js'].csvResponse('/api/classes/1/report.csv',{notifyAuth:()=>false});}catch{}
          if(status!==401)try{await __mods['api.js'].request('/api/classes/1/leaderboard');}catch{}
        }
        fetchImpl=async()=>response({code:'authentication_required',error:'Sign in required'},401);
        try{await __mods['api.js'].csvResponse('/api/classes/1/report.csv');}catch{}
        return JSON.stringify(events);
        """)
        self.assertEqual(result, 1)


class TestFrontendFlaskSessionBridge(AnalyticsTestCase):
    """Real modules + real Flask session/API, with a DOM double; not a browser."""

    def test_owner_statistics_csv_rankings_and_switch_with_actual_eligible_data(self):
        self.result(mode='ranked', rank_eligible=True, is_demo=True, wpm='52.3456', accuracy='97.1234')
        with self.app.app_context():
            empty = Classroom(instructor_id=self.instructor_id, class_name='Empty owned class', section='EMPTY')
            db.session.add(empty)
            db.session.commit()
            empty_id = empty.id
        self.login('instructor')
        calls = []

        async def fetch_from_flask(url, credentials, method):
            self.assertEqual(credentials, 'same-origin')
            self.assertEqual(method, 'GET')
            self.assertTrue(url.startswith('/api/classes'))
            response = self.client.get(url, buffered=True)
            try:
                calls.append((url, response.status_code))
                return json.dumps({'status': response.status_code,
                                   'body': response.get_json() if response.is_json else None,
                                   'type': response.content_type})
            finally:
                response.close()

        async def verify():
            js = FrontendRuntime()
            for control in CONTROLS:
                js.eval('get(' + json.dumps('#' + control) + ')')
            js.eval("get('#class-rank-difficulty').value='beginner';get('#statistics-filter').elements={class_id:get('#statistics-class')};get('#statistics-filter').values={get class_id(){return get('#statistics-class').value},difficulty:'beginner'};")
            js.load('main.js')
            try:
                return await exercise(js)
            finally:
                js.close()

        async def exercise(js):
            async with js.context.wrap_py_function(fetch_from_flask) as callback:
                js.context.eval('globalThis')['flaskFetch'] = callback
                js.eval("fetchImpl=async(url,options)=>{const r=JSON.parse(await flaskFetch(url,options.credentials,options.method??'GET'));return response(r.body,r.status,r.type);};")
                result = await js.context.eval("(async()=>{await __mods['main.js'].instructor({full_name:'Fixture owner'});await __mods['api.js'].csvResponse('/api/classes/" + str(self.class_id) + "/report.csv');await __mods['main.js'].classManagement();const populated=get('#class-rank-table').textContent;get('#owned-class').value='" + str(empty_id) + "';await get('#owned-class').onchange();return JSON.stringify({populated,empty:get('#class-rank-table').textContent,selection:get('#owned-class').value,difficulty:get('#class-rank-difficulty').value});})()")
                return json.loads(result)

        result = asyncio.run(verify())
        self.assertIn('52.3', result['populated'])
        self.assertIn('97.12%', result['populated'])
        self.assertIn('[Demo]', result['populated'])
        self.assertIn('No eligible ranked attempts', result['empty'])
        self.assertEqual(result['selection'], str(empty_id))
        self.assertEqual(result['difficulty'], 'beginner')
        self.assertIn((self.url('leaderboard') + '?difficulty=beginner', 200), calls)
        self.assertTrue(all(status == 200 for _, status in calls))
