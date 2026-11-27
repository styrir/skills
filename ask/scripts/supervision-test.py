#!/usr/bin/env python3
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

from supervise import group_members

ROOT = Path(__file__).resolve().parent

# The fixture clock advances on watcher events, not on how soon OS processes
# get scheduled. Replay fixtures keep time frozen; deadline fixtures tick only
# after the event that establishes what the watcher should be waiting for.
RUN_WITH_FIXTURE_CLOCK = '''
from pathlib import Path
import sys

sys.path.insert(0, sys.argv.pop(1))
from supervise import main
mode = sys.argv.pop(1)
status = Path(sys.argv[sys.argv.index('--outdir') + 1]) / 'status.jsonl'
now = 0

def clock():
    global now
    if mode == 'stream' or not status.exists():
        return 0
    events = status.read_text()
    if mode == 'first' and '"type": "available_commands"' in events:
        now = 3 if now else 0.25  # one watcher tick for the heartbeat before expiry
    if mode == 'wall' and '"event": "first_model_output"' in events:
        now = 5
    return now

raise SystemExit(main(clock=clock))
'''


class SupervisionTests(unittest.TestCase):
    def run_case(self, code, *, clock_mode='stream', adapter='grok-stream-surface.ts'):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name)
        (out / 'prompt.md').write_text('synthetic test')
        command = [sys.executable, '-c', RUN_WITH_FIXTURE_CLOCK, str(ROOT), clock_mode,
                   '--outdir', str(out), '--adapter', str(ROOT / adapter), '--transport', 'fixture',
                   '--first-output-seconds', '3', '--wall-seconds', '5',
                   '--heartbeat-seconds', '0.1', '--', sys.executable, '-c', code]
        # The repository runner bounds the whole suite. Don't race each fixture's
        # process startup and cleanup against a second wall-clock deadline.
        result = subprocess.run(command, capture_output=True)
        self.assertTrue((out / 'result.json').exists(), (result.returncode, result.stderr.decode()))
        return result, json.loads((out / 'result.json').read_text()), out

    def test_complete_modern_grok(self):
        proc, result, out = self.run_case('import json; print(json.dumps({"type":"tool_call","toolName":"read_file","status":"completed"})); print(json.dumps({"type":"text","data":"VERDICT: CONCUR\\n\\n1. café"})); print(json.dumps({"type":"end","stopReason":"EndTurn"}))')
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(result['status'], 'complete')
        self.assertIn('café', (out / 'artifact.md').read_text())
        self.assertGreater((out/'trace.jsonl').stat().st_size,0)
        records = [json.loads(x) for x in (out / 'status.jsonl').read_text().splitlines()]
        self.assertEqual(records[0]['event'], 'watcher_attached')
        self.assertEqual([x['seq'] for x in records], list(range(1,len(records)+1)))

    def test_partial_eof(self):
        proc, result, out = self.run_case('print(\'{"type":"text","data":"partial answer"}\')')
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(result['reason'], 'missing_completion')
        self.assertIn('partial answer', (out / 'partial.md').read_text())

    def test_length_and_error_cannot_pass(self):
        for ending in ['{"type":"end","stopReason":"Length"}', '{"type":"error","message":"max_tokens_truncation"}\n{"type":"end","stopReason":"EndTurn"}']:
            proc, result, _ = self.run_case('print(\'{"type":"text","data":"partial"}\'); print('+repr(ending)+')')
            self.assertNotEqual(proc.returncode, 0)
            self.assertEqual(result['status'], 'failed')

    def test_empty_and_malformed(self):
        for prefix, reason in [('', 'empty_answer'), ('not json\n', 'malformed_stream')]:
            with self.subTest(reason=reason):
                proc, result, _ = self.run_case('print('+repr(prefix+'{"type":"end","stopReason":"EndTurn"}')+')')
                self.assertNotEqual(proc.returncode, 0)
                self.assertEqual(result['reason'], reason)

    def test_first_output_timeout_and_heartbeat(self):
        proc, result, out = self.run_case('import signal; print(\'{"type":"available_commands"}\',flush=True); signal.pause()', clock_mode='first')
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(result['reason'], 'first_model_output_budget')
        self.assertIsNone(result['first_model_output_seconds'])
        records = [json.loads(line) for line in (out / 'status.jsonl').read_text().splitlines()]
        self.assertTrue(any(r['event'] == 'heartbeat' and r['state'] == 'waiting_for_model' for r in records))

    def test_wall_timeout_after_progress(self):
        _, result, _ = self.run_case('import signal; print(\'{"type":"text","data":"working"}\',flush=True); signal.pause()', clock_mode='wall')
        self.assertEqual(result['reason'], 'total_wall_budget')
        self.assertIsNotNone(result['first_model_output_seconds'])

    def test_split_chunks_and_redacted_stderr(self):
        _, result, out = self.run_case('import os,time; b=\'{"type":"text","data":"café"}\\n{"type":"end","stopReason":"EndTurn"}\\n\'.encode(); [os.write(1,bytes([x])) for x in b]; print("Bearer secretvalue api_key=sk-secretabcdefghi",file=__import__("sys").stderr)')
        self.assertEqual(result['status'], 'complete')
        self.assertIn('café', (out / 'trace.jsonl').read_text())
        self.assertNotIn('secretvalue', (out / 'stderr.log').read_text())

    def test_native_claude_and_codex_completion(self):
        for adapter, event in [('claude-stream-surface.ts',{'type':'result','subtype':'success','result':'review'}),
                               ('codex-stream-surface.ts',{'type':'item.completed','item':{'type':'agent_message','text':'review'}})]:
            code='print('+repr(json.dumps(event))+')'
            if adapter.startswith('codex'): code += '; print(\'{"type":"turn.completed"}\')'
            _, result, _ = self.run_case(code,adapter=adapter)
            self.assertEqual(result['status'],'complete')

    def test_codex_config_warning_does_not_mask_failures(self):
        warning = {"type": "error", "message": "Codex is ignoring 6 unrecognized configuration settings. Check for typos or deprecated settings.\n  user (/example/config.toml): `network_access` is ignored.\n  ... and 5 more ignored settings."}
        answer = {"type": "item.completed", "item": {"type": "agent_message", "text": "source-anchored review"}}
        terminal = {"type": "turn.completed"}
        cases = [
            ([warning, answer, terminal], "complete"),
            ([warning, answer], "failed"),
            ([warning, terminal], "failed"),
            ([warning, answer, {"type": "error", "message": "authentication failed"}, terminal], "failed"),
            ([warning, answer, {"type": "turn.failed"}, terminal], "failed"),
            # An unrecognised error before the turn is waived only by a completed turn and an answer.
            ([dict(warning, message=warning["message"] + "\nProvider request failed"), answer, terminal], "complete"),
            ([{"type": "error", "message": "unknown warning"}, answer, terminal], "complete"),
            ([{"type": "error", "message": "unknown warning"}, answer], "failed"),
            ([{"type": "error", "message": "unknown warning"}, terminal], "failed"),
            ([answer, {"type": "error", "message": "unknown warning"}, terminal], "failed"),
            ([{"type": "turn.started"}, {"type": "error", "message": "unknown warning"}, answer, terminal], "failed"),
        ]
        for events, expected in cases:
            with self.subTest(events=events):
                code = "print(" + repr("\n".join(json.dumps(e) for e in events)) + ")"
                proc, result, out = self.run_case(code, adapter="codex-stream-surface.ts")
                self.assertEqual(result["status"], expected, proc.stderr)
                if warning in events:
                    self.assertIn("unrecognized configuration", (out / "trace.jsonl").read_text())
        item_warning = {"type": "item.completed", "item": {"type": "error", "message": warning["message"]}}
        code = "print(" + repr("\n".join(json.dumps(e) for e in [item_warning, answer, terminal])) + ")"
        _, result, _ = self.run_case(code, adapter="codex-stream-surface.ts")
        self.assertEqual(result["status"], "complete")

    def test_codex_startup_notices_before_a_completed_turn(self):
        # Event sequence of a real run (codex-cli 0.169.0, 2026-11-16) that was recorded as failed:
        # the notices arrive twice as error items before turn.started. Answer text and paths replaced.
        deprecated = "`[features].multi_agent` is deprecated. It still controls the V1 fallback. `[agents].enabled = false` disables subagent tools even when the model selects a subagent version, unless `[features].multi_agent_v2` is enabled."
        ignored = "Codex is ignoring 6 unrecognized configuration settings. Check for typos or deprecated settings.\n  user (/example/config.toml): `network_access` is ignored.\n  user (/example/config.toml): `sandbox_workspace_write.developer_instructions` is ignored.\n  user (/example/config.toml): `sandbox_workspace_write.model` is ignored.\n  ... and 3 more ignored settings."
        notices = [{"type": "item.completed", "item": {"id": f"item_{i}", "type": "error", "message": m}}
                   for i, m in enumerate([deprecated, ignored, deprecated, ignored])]
        answer = {"type": "item.completed", "item": {"id": "item_4", "type": "agent_message", "text": "VERDICT: OPEN"}}
        done = {"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 1}}
        start = [{"type": "thread.started", "thread_id": "t"}, *notices, {"type": "turn.started"}]

        def run(events):
            code = "print(" + repr("\n".join(json.dumps(e) for e in events)) + ")"
            _, result, out = self.run_case(code, adapter="codex-stream-surface.ts")
            return result, json.loads((out / "stream-result.json").read_text())

        result, stream = run([*start, answer, done])
        self.assertEqual(result["status"], "complete")
        self.assertEqual(stream["failures"], [])
        self.assertEqual(stream["waived"], [deprecated, deprecated])

        for events in ([*start, answer], [*start, done]):
            with self.subTest(events=events):
                result, stream = run(events)
                self.assertEqual(result["status"], "failed")
                self.assertEqual(result["reason"], deprecated)
                self.assertEqual(stream["waived"], [])

    def test_signal_cancellation_and_child_drain(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d); (out/'prompt.md').write_text('test')
            proc=subprocess.Popen([sys.executable,str(ROOT/'supervise.py'),'--outdir',d,'--adapter',str(ROOT/'grok-stream-surface.ts'),'--transport','fixture','--',sys.executable,'-c','import time; time.sleep(30)'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            self.addCleanup(lambda: proc.poll() is None and proc.kill())
            deadline=time.monotonic()+3
            while not (out/'status.jsonl').exists() or 'started' not in (out/'status.jsonl').read_text():
                self.assertLess(time.monotonic(),deadline); time.sleep(.02)
            proc.terminate(); proc.wait(timeout=8)
            result=json.loads((out/'result.json').read_text())
            self.assertEqual(result['status'],'cancelled')

    def test_watcher_loss_guard(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d); (out/'prompt.md').write_text('test')
            code = 'import signal; print(\'{"type":"text","data":"running"}\', flush=True); signal.pause()'
            proc=subprocess.Popen([sys.executable,str(ROOT/'supervise.py'),'--outdir',d,'--adapter',str(ROOT/'grok-stream-surface.ts'),'--transport','fixture','--',sys.executable,'-c',code],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            self.addCleanup(lambda: proc.poll() is None and proc.kill())
            deadline=time.monotonic()+4
            # The model output proves the guard launched its child; 'started' doesn't.
            while not (out/'status.jsonl').exists() or '"event": "first_model_output"' not in (out/'status.jsonl').read_text():
                self.assertLess(time.monotonic(),deadline); time.sleep(.02)
            records = (json.loads(line) for line in (out/'status.jsonl').read_text().splitlines())
            started = next(record for record in records if record['event'] == 'started')
            proc.kill(); proc.wait(timeout=3)
            # The guard writes its receipt before signalling the model. Wait for
            # both groups to exit so the adapter can't write into the temp dir
            # while its context manager is removing it.
            while group_members(started['provider_pid']) or group_members(started['adapter_pid']):
                self.assertLess(time.monotonic(),deadline); time.sleep(.02)
            self.assertEqual(json.loads((out/'watcher-loss.json').read_text())['reason'],'watcher_lost')

    def test_runner_freezes_source_before_child_launch(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); source=root/'source'; shutil.copytree(ROOT.parent,source)
            tools=root/'bin'; tools.mkdir(); stub=tools/'grok'
            release = root / 'release-provider'
            stub.write_text('#!/bin/bash\nif [ "$1" = models ]; then echo "You are logged in"; exit 0; fi\nprintf \'{"type":"text","data":"frozen"}\\n\'\nwhile [ ! -f "$ASK_TEST_RELEASE" ]; do sleep .02; done\nprintf \'{"type":"end","stopReason":"EndTurn"}\\n\'\n')
            stub.chmod(0o755); config=root/'config.toml';config.write_text('')
            out=root/'output'
            env=dict(os.environ,PATH=str(tools)+os.pathsep+os.environ['PATH'],ASK_GROK_CONFIG=str(config),
                     ASK_TEST_RELEASE=str(release))
            proc=subprocess.Popen(['bash',str(source/'scripts/ask.sh'),'grok','-o',str(out),'synthetic'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            self.addCleanup(lambda: proc.poll() is None and proc.kill())
            deadline=time.monotonic()+6
            while not (out/'status.jsonl').exists() or 'started' not in (out/'status.jsonl').read_text():
                self.assertLess(time.monotonic(),deadline);time.sleep(.02)
            (source/'scripts/ask.sh').write_text('#!/bin/bash\nexit 99\n')
            (source/'scripts/grok-stream-surface.ts').write_text('throw new Error("changed source");')
            release.touch()
            proc.wait(timeout=8)
            self.assertEqual(proc.returncode,0)
            self.assertEqual(json.loads((out/'result.json').read_text())['status'],'complete')

    def test_empty_replay_cannot_overwrite_answer(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d); trace=out/'trace.jsonl';trace.write_text('')
            artifact=out/'artifact.md';artifact.write_text('preserved review')
            result=subprocess.run(['node','--experimental-strip-types',str(ROOT/'grok-stream-surface.ts'),'--from-file',str(trace),str(artifact)],capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(artifact.read_text(),'preserved review')


if __name__=='__main__': unittest.main()
