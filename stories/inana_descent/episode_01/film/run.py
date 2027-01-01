import zipfile,os,sys,subprocess
os.chdir('/content')
zipfile.ZipFile('sync.zip').extractall('inana')
subprocess.run([sys.executable,'-u','align.py'],cwd='inana',check=True)
