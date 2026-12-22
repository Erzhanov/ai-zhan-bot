# Барлық жол осы жерде. Басқа файлдарда жолды қолмен жазбаңыз.
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
# Хаттамалардың толық мәтіні жобаға кірмейді (1,6 ГБ): тек деректі қайта құрғанда керек. Басқа жерде болса, айнымалымен көрсетіңіз.
PROTOCOLS = os.environ.get('AIZHAN_PROTOCOLS') or os.path.join(ROOT, '..', 'medelement_export', 'protocols')
AGENTS = os.environ.get('AIZHAN_AGENTS') or os.path.join(ROOT, '..', 'AI-ZHAN_agents')
