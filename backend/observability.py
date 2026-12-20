"""Aggregate counters only, served through authenticated /v1/status."""
from pathlib import Path
import os
import shutil
import time


def sample():
    output={'sample_ms':time.time_ns()//1000000}
    try:
        output['load_1m']=os.getloadavg()[0]
        output['cpu_count']=os.cpu_count()
        output['free_disk_bytes']=shutil.disk_usage('.').free
        mem={x.split(':')[0]:int(x.split()[1])*1024 for x in Path('/proc/meminfo').read_text().splitlines()}
        output['available_ram_bytes']=mem['MemAvailable']
        output['rss_bytes']=int(Path('/proc/self/statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE')
        rows=[line.split(':')[1].split() for line in Path('/proc/net/dev').read_text().splitlines()[2:]
              if line.split(':')[0].strip()!='lo']
        output['rx_bytes']=sum(int(row[0]) for row in rows)
        output['tx_bytes']=sum(int(row[8]) for row in rows)
    except (OSError,ValueError,KeyError,IndexError,AttributeError):
        output['partial']=True
    return output
