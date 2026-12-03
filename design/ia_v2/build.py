import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'html'), exist_ok=True)
import pages_a
pages_a.build()
for m in ('pages_b', 'pages_c'):
    try: __import__(m).build()
    except ImportError as e:
        if m not in str(e): raise
