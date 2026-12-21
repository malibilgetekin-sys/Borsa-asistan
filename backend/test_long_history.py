import unittest,tempfile,json,importlib.util
from pathlib import Path
import continuity,cost_cycle

class History(unittest.TestCase):
    def test_spill_and_restart(self):
        with tempfile.TemporaryDirectory() as d:
            def start():return continuity.Store(d,'a'*40,cost_cycle.Monitor())
            s=start()
            s.pending_archive.append(dict(symbol='ABC',state='İZLE',change=-1,change_15=2,change_1440=0))
            s.memory={'ABC':[dict(state='YENİDEN ALIM İZLE',change=1,change_60=3),dict(state='BEKLE',change=1)]}
            view=s.performance()
            for value in ('5 dk · 2/2','15 dk · 0/1','60 dk · 1/1','24 sa · 0/1','ölçülmeyen 1'):
                self.assertIn(value,view)
            s.save()
            s.save()
            self.assertEqual(s.performance(),view)
            s.db.close()
            s=start()
            self.assertEqual(s.performance(),view)
            s.db.close()

    def test_elapsed_not_accelerated(self):
        spec=importlib.util.spec_from_file_location('soak_report',Path(__file__).resolve().parents[1]/'deploy/soak_report.py')
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        def point(t):return json.dumps(dict(events=t//10+1,elapsed=t,cpu=1,peak_kib=1,bytes=1,local_ms=1,complete=t>=86400)).encode()
        self.assertFalse(mod.report(point(0))['complete'])
        with self.assertRaises(ValueError):mod.report(point(0)+b'\n'+point(86400))
        self.assertTrue(mod.report(b'\n'.join(point(t) for t in range(0,86401,60)))['complete'])
