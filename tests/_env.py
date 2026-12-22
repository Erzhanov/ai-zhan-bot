# Тесттерге ортақ: app папкасын импортқа қосады
import os, sys
TESTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TESTS, '..', 'app'))
from paths import DATA, PROTOCOLS, AGENTS, ROOT  # noqa
