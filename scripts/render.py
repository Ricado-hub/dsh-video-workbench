import sys
from pathlib import Path
wh,src,dest=map(Path,sys.argv[1:])
sys.path.insert(0,str(wh))
import fast
if dest.exists():raise FileExistsError(dest)
fast.gpu_run(src,dest,master_crf=4)
