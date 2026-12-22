# AI-ZHAN: python run.py — чат-бет | python run.py chat — терминал | python run.py test — тесттер
import os, runpy, subprocess, sys
R = os.path.dirname(os.path.abspath(__file__)); m = sys.argv[1] if len(sys.argv) > 1 else 'web'
if m == 'test': sys.exit(subprocess.call([sys.executable, os.path.join(R, 'tests', 'run_all.py')]))
f = {'web': 'web.py', 'chat': 'dialog.py'}.get(m)
if not f: sys.exit('Қолданылуы: python run.py [web|chat|test]')
sys.path.insert(0, os.path.join(R, 'app')); sys.argv = [f] + sys.argv[2:]
runpy.run_path(os.path.join(R, 'app', f), run_name='__main__')
