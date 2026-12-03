import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'html'), exist_ok=True)
for m in sys.argv[1:] or ['pages1', 'pages2', 'pages3', 'pages4', 'pages5', 'pages6']:
    try: __import__(m).build()
    except ImportError as e:
        if m not in str(e): raise
