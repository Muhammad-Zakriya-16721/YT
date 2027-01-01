import concurrent.futures,subprocess,sys
from pathlib import Path
def run(pair):
 subprocess.run([sys.executable,'run.py',*pair.split()],check=True)
 with open('completed.log','a') as log:log.write(pair+'\n')
if __name__=='__main__':
 jobs=Path('ranges.txt').read_text().splitlines()
 finished=set(Path('completed.log').read_text().splitlines()) if Path('completed.log').exists() else set()
 with concurrent.futures.ThreadPoolExecutor(2) as pool:
  list(pool.map(run,[p for p in jobs if p not in finished]))
