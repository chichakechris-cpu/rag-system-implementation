import pstats

STATSPATH = "profile_results.prof"
TARGETFILE = "ragsystem.py"
REPORTSPATH = "profile_report.txt"

with open(REPORTSPATH, "w") as stream:
    stats = pstats.Stats(STATSPATH,stream = stream).strip_dirs().sort_stats("cumtime")
    
    stats.print_stats(TARGETFILE)
    