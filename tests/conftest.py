import sys, os
# Add core to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
# Add hvac repository path
REPO_PATH = r"d:\01.ANTIGRAVITY_SKILLS\04.ANTIGRAVITY_OBSIDIAN\50_MEP\Repositories\python-hvac"
if REPO_PATH not in sys.path:
    sys.path.append(REPO_PATH)
