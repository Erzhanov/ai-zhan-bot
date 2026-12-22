# Барлық тест: python tests/run_all.py   (Ollama керек емес)
import os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); bad = 0
for f in ('test_dialog.py', 'test_web.py', 'eval_protocols.py'):
    r = subprocess.run([sys.executable, os.path.join(H, f)], capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'))
    lines = [l for l in r.stdout.split('\n') if l.startswith('✗') or 'НӘТИЖЕ' in l or 'Қосымша:' in l or 'Чат-бет:' in l or 'жинағы:' in l]
    print('\n'.join(lines) or r.stderr[-1500:]); bad += r.returncode != 0
print('БӘРІ ӨТТІ' if not bad else f'ҚАТЕ: {bad} файл'); sys.exit(1 if bad else 0)
