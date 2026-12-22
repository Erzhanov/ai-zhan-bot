# Барлық деректі қайта құру (хаттама мәтіндері керек): python build/rebuild_all.py   | тек сөздік пен карта: python build/rebuild_all.py quick
import os, subprocess, sys
B = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(B, '..', 'tests')
full = ['build_disease_map.py', 'add_extra.py', 'build_terms.py', 'build_exams.py', 'build_question_cards_terms.py', 'apply_gold.py', 'build_common.py']
steps = full if 'quick' not in sys.argv else ['build_terms.py', 'build_question_cards_terms.py', 'apply_gold.py', 'build_common.py']
for s in steps:
    print('>>', s, flush=True); subprocess.run([sys.executable, os.path.join(B, s)], check=True, stdout=subprocess.DEVNULL if '-q' in sys.argv else None)
subprocess.run([sys.executable, os.path.join(T, 'run_all.py')], check=True)
