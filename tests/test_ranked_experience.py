# Developer: Codex; activity: ranked rendering, countdown and persisted scoring regressions.
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from extensions import db
from models import TypingAttempt, PipelineRun
from services.attempt_service import build_target
from tests.analytics_helpers import AnalyticsTestCase
from tests.frontend_runtime import FrontendRuntime


class TestRankedPassageFrontend(unittest.TestCase):
    """Real JavaScript in embedded V8 with a DOM double, not a browser."""

    def setUp(self):
        self.js = FrontendRuntime()
        self.addCleanup(self.js.close)
        self.js.eval("""
        for(const id of ['typing-input','submit-attempt','cancel-attempt','typing-status','target',
                         'character-count','typing-progress','typing-progress-label','typing-progress-value',
                         'typing-progress-hint','typing-progress-threshold','timer','timer-label','test-difficulty'])get('#'+id);
        let clock=Date.parse('2026-12-12T00:00:00Z'),timer,writes=0,payload,destination='';
        Date.now=()=>clock;globalThis.__testSetInterval=fn=>{timer=fn;return 1};
        location.assign=url=>destination=url;
        fetchImpl=async(url,options)=>{
          if(url==='/api/auth/csrf')return response({csrf_token:'test'});
          if(options.method==='PUT'){writes++;payload=JSON.parse(options.body);return response({status:'completed'});}
          throw Error('Unexpected request');
        };
        """)
        self.js.load('typing.js')

    def arena(self, mode='ranked', target='abc'):
        import json
        self.js.eval("__mods['typing.js'].saveAttempt({id:7,target_text:"
                     + json.dumps(target) + ",mode:" + json.dumps(mode) + ",difficulty:'beginner',"
                     "started_at:new Date(clock+3000).toISOString(),"
                     "deadline_at:new Date(clock+63000).toISOString(),"
                     "server_now:new Date(clock).toISOString()},{mode:'ranked'});"
                     "__mods['typing.js'].initTyping();")

    def test_three_second_preparation_then_sixty_seconds(self):
        self.arena()
        result = self.js.run("""
        const before={timer:get('#timer').textContent,disabled:get('#typing-input').disabled};
        await get('#typing-input').emit('keydown',{key:'a'});
        clock+=3000;timer();const started={timer:get('#timer').textContent,value:get('#typing-input').value};
        clock+=60000;timer();timer();for(let i=0;i<30;i++)await Promise.resolve();
        return JSON.stringify({before,started,writes,payload,destination});
        """)
        self.assertEqual(result['before'], {'timer': '03', 'disabled': True})
        self.assertEqual(result['started'], {'timer': '01:00', 'value': ''})
        self.assertEqual(result['writes'], 1)
        self.assertEqual(result['payload'], {'events': []})
        self.assertEqual(result['destination'], '/results/7')

    def test_counter_highlights_exhaustion_and_no_loop(self):
        self.arena()
        result = self.js.run("""
        clock+=3000;timer();
        for(const key of ['a','x','c','d','Backspace'])await get('#typing-input').emit('keydown',{key});
        await window.emit('pagehide');
        const characters=get('#target').children.flatMap(c=>c.children);
        const before={count:get('#character-count').textContent,value:get('#typing-input').value,
          classes:characters.map(c=>c.className),disabled:get('#typing-input').disabled,
          submit:get('#submit-attempt').disabled,status:get('#typing-status').textContent};
        await get('#submit-attempt').emit('click');const earlyWrites=writes;
        clock+=60000;timer();for(let i=0;i<30;i++)await Promise.resolve();
        return JSON.stringify({before,earlyWrites,writes,payload});
        """)
        self.assertEqual(result['before']['count'], '3 typed')
        self.assertEqual(result['before']['value'], 'axc')
        self.assertEqual(result['before']['classes'], ['correct', 'wrong', 'correct'])
        self.assertTrue(result['before']['disabled'])
        self.assertTrue(result['before']['submit'])
        self.assertEqual(result['earlyWrites'], 0)
        self.assertEqual(result['writes'], 1)
        self.assertEqual(len(result['payload']['events']), 3)

    def test_ranked_progress_waits_and_passes_at_ninety_percent(self):
        self.arena('ranked', 'abcdefghij')
        before = self.js.run("""
        return JSON.stringify({value:Number(get('#typing-progress').value),label:get('#typing-progress-label').textContent,
          shown:get('#typing-progress-value').textContent,neutral:get('#typing-progress').classList.contains('is-neutral'),
          threshold:get('#typing-progress-threshold').hidden,valuetext:get('#typing-progress')['aria-valuetext']});
        """)
        self.assertEqual(before['value'], 0)
        self.assertTrue(before['neutral'])
        self.assertEqual(before['shown'], '—')
        self.assertFalse(before['threshold'])
        self.assertIn('90 percent', before['valuetext'])
        result = self.js.run("""
        clock+=3000;timer();
        for(const key of 'abcdefghiX')await get('#typing-input').emit('keydown',{key});
        return JSON.stringify({value:Number(get('#typing-progress').value),label:get('#typing-progress-label').textContent,
          shown:get('#typing-progress-value').textContent,hint:get('#typing-progress-hint').textContent,
          pass:get('#typing-progress').classList.contains('is-pass'),fail:get('#typing-progress').classList.contains('is-fail'),
          threshold:get('#typing-progress-threshold').hidden,valuetext:get('#typing-progress')['aria-valuetext']});
        """)
        self.assertEqual(result['value'], 90)
        self.assertEqual(result['shown'], '90.00%')
        self.assertIn('RANKED ELIGIBILITY', result['label'])
        self.assertIn('Accuracy requirement met', result['hint'])
        self.assertTrue(result['pass'])
        self.assertFalse(result['fail'])
        self.assertFalse(result['threshold'])
        self.assertIn('server', result['valuetext'])

    def test_ranked_progress_fails_below_ninety_percent(self):
        self.arena('ranked', 'abcdefghij')
        result = self.js.run("""
        clock+=3000;timer();
        for(const key of 'abcdefghXX')await get('#typing-input').emit('keydown',{key});
        return JSON.stringify({value:Number(get('#typing-progress').value),shown:get('#typing-progress-value').textContent,
          hint:get('#typing-progress-hint').textContent,pass:get('#typing-progress').classList.contains('is-pass'),
          fail:get('#typing-progress').classList.contains('is-fail'),threshold:get('#typing-progress-threshold').hidden,
          valuetext:get('#typing-progress')['aria-valuetext']});
        """)
        self.assertEqual(result['value'], 80)
        self.assertEqual(result['shown'], '80.00%')
        self.assertIn('Below the 90% accuracy requirement', result['hint'])
        self.assertTrue(result['fail'])
        self.assertFalse(result['pass'])
        self.assertFalse(result['threshold'])
        self.assertIn('Below the 90 percent requirement', result['valuetext'])

    def test_practice_progress_tracks_passage_completion(self):
        self.arena('practice', 'abcd')
        result = self.js.run("""
        clock+=3000;timer();
        for(const key of 'ab')await get('#typing-input').emit('keydown',{key});
        const half={value:Number(get('#typing-progress').value),shown:get('#typing-progress-value').textContent,
          label:get('#typing-progress-label').textContent,hint:get('#typing-progress-hint').textContent,
          neutral:get('#typing-progress').classList.contains('is-neutral'),threshold:get('#typing-progress-threshold').hidden,
          valuetext:get('#typing-progress')['aria-valuetext']};
        for(const key of 'cd')await get('#typing-input').emit('keydown',{key});
        const done={value:Number(get('#typing-progress').value),shown:get('#typing-progress-value').textContent,
          hint:get('#typing-progress-hint').textContent,pass:get('#typing-progress').classList.contains('is-pass'),
          submit:get('#submit-attempt').disabled};
        return JSON.stringify({half,done});
        """)
        self.assertEqual(result['half']['value'], 50)
        self.assertEqual(result['half']['shown'], '50.0%')
        self.assertIn('PRACTICE COMPLETION', result['half']['label'])
        self.assertIn('2 of 4 characters typed', result['half']['hint'])
        self.assertTrue(result['half']['neutral'])
        self.assertTrue(result['half']['threshold'])
        self.assertIn('50.0 percent complete', result['half']['valuetext'])
        self.assertEqual(result['done']['value'], 100)
        self.assertEqual(result['done']['shown'], '100.0%')
        self.assertIn('Passage complete', result['done']['hint'])
        self.assertTrue(result['done']['pass'])
        self.assertFalse(result['done']['submit'])

    def test_practice_keeps_actual_counter_and_early_finish(self):
        self.arena('practice')
        result = self.js.run("""
        clock+=3000;timer();for(const key of ['a','b','c'])await get('#typing-input').emit('keydown',{key});
        const count=get('#character-count').textContent;
        await get('#submit-attempt').emit('click');return JSON.stringify({count,writes,destination});
        """)
        self.assertEqual(result, {'count': '3 / 3', 'writes': 1, 'destination': '/results/7'})

    def test_forward_window_keeps_nodes_indices_and_bounded_rendering(self):
        result = self.js.run("""
        const text=Array.from({length:250},(_,i)=>`word${i} `).join('');
        const view=__mods['passage.js'].createPassageView(get('#target'),text);
        let previous=0,observed=0;
        for(let cursor=0;cursor<=text.length;cursor++){
          const old=new Map(get('#target').children.flatMap(c=>c.children).map(c=>[c.dataset.index,c]));
          view.update(text.slice(0,cursor));const blocks=get('#target').children;
          const chars=blocks.flatMap(c=>c.children);observed=Math.max(observed,chars.length);
          const start=Number(blocks[0].dataset.start);if(start<previous)throw Error('Window reset');previous=start;
          for(const c of chars){if(c.textContent!==text[Number(c.dataset.index)])throw Error('Wrong index');
            if(old.has(c.dataset.index)&&old.get(c.dataset.index)!==c)throw Error('Retained character replaced');}
          const active=chars.filter(c=>c.className==='current');
          if(cursor<text.length&&(active.length!==1||Number(active[0].dataset.index)!==cursor))throw Error('Cursor desynchronized');
        }
        return JSON.stringify({observed,start:previous});
        """)
        self.assertLessEqual(result['observed'], 360)
        self.assertGreater(result['start'], 1000)


class TestRankedSavedResults(AnalyticsTestCase):
    def submit_ranked(self, *, offset_ms=1000, mistakes=0, difficulty='beginner'):
        self.login()
        csrf = self.client.get('/api/auth/csrf').get_json()['csrf_token']
        headers = {'X-CSRFToken': csrf}
        started = self.client.post('/api/attempts', json={
            'mode': 'ranked', 'duration_seconds': 60, 'difficulty': difficulty,
            'class_id': self.class_id
        }, headers=headers)
        self.assertEqual(started.status_code, 201, started.get_json())
        data = started.get_json()
        deadline = datetime.fromisoformat(data['deadline_at'])
        self.assertEqual(data['preparation_seconds'], 3)
        self.assertEqual(deadline - datetime.fromisoformat(data['started_at']), timedelta(seconds=60))
        events = [{'seq': i+1, 't_ms': (i+1)*100, 'type': 'char',
                   'char': ('~' if i < mistakes else char)}
                  for i, char in enumerate(data['target_text'][:20])]
        with patch('routes.attempts.submission_received_at', return_value=deadline+timedelta(milliseconds=offset_ms)):
            response = self.client.put('/api/attempts/'+str(data['id']), json={'events': events}, headers=headers)
        return data, response, events, headers

    def test_all_difficulties_partial_low_speed_scores_saved_and_ranked(self):
        for difficulty in ('beginner', 'intermediate', 'advanced'):
            with self.subTest(difficulty=difficulty):
                data, response, events, headers = self.submit_ranked(difficulty=difficulty, mistakes=1)
                self.assertEqual(response.status_code, 200, response.get_json())
                result = response.get_json()
                self.assertEqual(result['wpm'], 3.8)
                self.assertEqual(result['accuracy'], 95.0)
                self.assertEqual(result['incorrect_chars'], 1)
                self.assertTrue(result['rank_eligible'])
                member = self.get_json('leaderboard', {'difficulty': difficulty})
                self.assertEqual(len(member['leaderboard']), 1)
                self.assertEqual(member['leaderboard'][0]['wpm'], 3.8)
                self.login('instructor')
                self.assertEqual(self.get_json('leaderboard', {'difficulty': difficulty}), member)
                with self.app.app_context():
                    attempt = db.session.get(TypingAttempt, data['id'])
                    self.assertEqual(attempt.status, 'completed')
                    self.assertEqual(attempt.typed_text, ''.join(e['char'] for e in events))
                    run = db.session.scalar(db.select(PipelineRun).order_by(PipelineRun.id.desc()))
                    self.assertEqual(run.status, 'done')
                    self.assertEqual(len(run.stage_logs), 6)

    def test_below_accuracy_rule_completes_but_is_excluded(self):
        _, response, _, _ = self.submit_ranked(mistakes=3)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['accuracy'], 85.0)
        self.assertFalse(response.get_json()['rank_eligible'])
        self.assertEqual(self.get_json('leaderboard')['leaderboard'], [])

    def test_grace_boundary_duplicate_and_late_rejection(self):
        data, response, events, headers = self.submit_ranked(offset_ms=5000)
        self.assertEqual(response.status_code, 200)
        deadline = datetime.fromisoformat(data['deadline_at'])
        with patch('routes.attempts.submission_received_at', return_value=deadline+timedelta(seconds=5)):
            duplicate = self.client.put('/api/attempts/'+str(data['id']), json={'events': events}, headers=headers)
        self.assertEqual(duplicate.status_code, 409)
        late, response, _, _ = self.submit_ranked(offset_ms=5001)
        self.assertEqual(response.status_code, 409)
        with self.app.app_context():
            self.assertEqual(db.session.get(TypingAttempt, late['id']).status, 'expired')

    def test_legacy_ranked_target_is_unchanged(self):
        original = 'A short original benchmark sentence.'
        self.assertEqual(build_target(original), ' '.join([original]*230)[:8000])
