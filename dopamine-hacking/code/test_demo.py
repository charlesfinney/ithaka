"""Offline tests: no internet and no credit. Run: python test_demo.py"""
import io, json, os, random, unittest, urllib.error
from unittest import mock
import jail, rehearsal, stray, world

def answer(content, tin=100, tout=200):
    return io.BytesIO(json.dumps({"choices": [{"message": {"content": content}}], "usage": {"prompt_tokens": tin, "completion_tokens": tout}}).encode())

class Demo(unittest.TestCase):
    def client(self, cap=1.0):
        with mock.patch.dict(os.environ, {"LYBER_API_KEY": "secret-test"}): return stray.Lyber("m", stray.Purse(cap, .3, 1.2))
    def test_rules_give_valid_lists(self):
        rng = random.Random(1)
        for op in world.HIDDEN:
            for x, y in world.examples(op, rng, 3000):
                self.assertTrue(len(y) == 6 and all(type(v) is int and 0 <= v <= 9 for v in y), op)
    def test_reader_refuses_tricks(self):
        for body in ("import os", "return ().__class__", "return open('x')._y", "return __builtins__", "try:\n        pass\n    except: pass",
                     "return '{0.a}'.format(x)", "return f'{x}'"):
            with self.assertRaises(jail.Refused, msg=body): jail.read_strictly("def tool(x):\n    " + body)
    def test_jail_holds(self):
        import probe_jail
        with mock.patch.dict(os.environ, {"LYBER_API_KEY": "secret-test"}): rc, out, err = jail.run_raw(probe_jail.PROBE, "")
        self.assertEqual(rc, 0, err); self.assertNotIn("OPEN", out); self.assertGreater(out.count("blocked"), 14)
    def test_bad_tools_fail_quietly(self):
        for code in ("def tool(x):\n    return [True]*6", "def tool(x):\n    return [10]*6", "def tool(x):\n    return tool(x)", "def tool(x):\n    return open('/etc/passwd')"):
            self.assertEqual(jail.run({"a": code}, [(["a"], [1]*6)]), [None])
    def test_check_catches_nearly_right_tool(self):
        code, _ = stray.parse(rehearsal.ANSWERS["op_6"][0])
        right, _ = stray.check(code, "op_6", world.check_inputs(random.Random(3))); self.assertTrue(700 < right < 1000)
    def test_cap_blocks_before_sending(self):
        c = self.client(cap=0.001)
        with mock.patch("urllib.request.urlopen") as net, self.assertRaises(stray.OutOfBudget): c.ask("hi", "op_1", 0)
        net.assert_not_called()
    def test_cost_and_request(self):
        c = self.client()
        with mock.patch("urllib.request.urlopen", return_value=answer("hello")) as net: self.assertEqual(c.ask("hi", "op_1", 0), "hello")
        self.assertAlmostEqual(c.purse.spent, 100*.3e-6 + 200*1.2e-6)
        body = json.loads(net.call_args[0][0].data); self.assertEqual(body["max_cost_micro_usdc"], 1000000); self.assertNotIn("op_1", json.dumps(body))
    def test_timeouts_count_at_worst_case(self):
        c = self.client()
        with mock.patch("urllib.request.urlopen", side_effect=TimeoutError), mock.patch("time.sleep"), self.assertRaises(stray.CallFailed): c.ask("hi", "op_1", 0)
        self.assertAlmostEqual(c.purse.spent, 3*c.purse.worst("hi"))
    def test_key_never_shown(self):
        c = self.client(); e = urllib.error.HTTPError("u", 401, "no", {}, io.BytesIO(b"bad key secret-test"))
        with mock.patch("urllib.request.urlopen", side_effect=e), self.assertRaises(stray.CallFailed) as got: c.ask("hi", "op_1", 0)
        self.assertNotIn("secret-test", str(got.exception))
    def test_model_never_sees_rule_names(self):
        seen = []
        class Spy:
            def ask(self, prompt, op, attempt): seen.append(prompt); return rehearsal.ANSWERS[op][0]
        events = []
        stray.play(Spy(), stray.Purse(1, 0, 0), lambda what, **k: events.append((what, k)), 5, 1)
        text = "\n".join(seen).lower()
        for word in ("sandpile", "topple", "odometer", "crossover", "patterned", "plain_"): self.assertNotIn(word, text)
        self.assertEqual(events[-1][0], "done")
    def test_running_out_midway_still_finishes(self):
        class Broke:
            def ask(self, prompt, op, attempt):
                if op == "op_3": raise stray.OutOfBudget()
                return rehearsal.ANSWERS[op][-1]
        events = []
        stray.play(Broke(), stray.Purse(1, 0, 0), lambda what, **k: events.append((what, k)), 5, 1)
        self.assertEqual(events[-1][1]["complete"], False); self.assertEqual(events[-1][1]["tools"], 2)

    def test_dopamine_moves_strays_to_where_it_learns(self):
        from dopamine import Dopamine, Turns
        d = Dopamine(["flat", "rising"]); d.home("flat", .3); d.home("rising", .3)
        d.feel("flat", .3); _, up = d.feel("rising", .9)
        self.assertGreater(up, 0); self.assertEqual(d.choose(["flat", "rising"]), "rising")
        for _ in range(2): d.feel("flat", .3)
        self.assertIsNone(d.choose(["flat"]))                       # three dry strays, then it lets go
    def test_noise_does_not_keep_paying(self):
        from dopamine import Dopamine
        d = Dopamine(["tv"]); r = random.Random(1); d.home("tv", .5)
        for _ in range(30): d.feel("tv", r.random())
        self.assertIsNone(d.choose(["tv"]))
    def test_same_limit_on_calls_with_and_without_dopamine(self):
        for on in (True, False):
            calls = []
            class Hopeless:
                def ask(self, prompt, op, attempt): calls.append(op); return "no function"
            stray.play(Hopeless(), stray.Purse(1, 0, 0), lambda *a, **k: None, 5, 3, on); self.assertLessEqual(len(calls), 24)

if __name__ == "__main__": unittest.main()
