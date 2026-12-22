# build скрипттеріне ортақ: app папкасын импортқа қосады
import os, sys
BUILD = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BUILD, '..', 'app'))
from paths import DATA, PROTOCOLS, AGENTS, ROOT  # noqa
