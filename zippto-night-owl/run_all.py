"""Rebuild the submission from the original dataset, then validate."""
from pathlib import Path
import subprocess, sys
ROOT=Path(__file__).resolve().parent
for script in ['build_data','answer_questions','experiment','bonus','dashboard_export','make_dashboard_html','make_report']:
    subprocess.run([sys.executable,str(ROOT/'src'/f'{script}.py')],cwd=ROOT,check=True)
subprocess.run([sys.executable,str(ROOT/'tests/test_reconciliation.py')],cwd=ROOT,check=True)
