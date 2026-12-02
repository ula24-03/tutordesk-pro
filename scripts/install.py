"""Install application dependencies in an isolated local environment."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / '.venv'


def main():
    parser = argparse.ArgumentParser(description='TutorDesk Pro installer')
    parser.add_argument('--dev', action='store_true', help='Install test dependencies too')
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error('Python 3.11 yoki yangi versiyasi kerak.')
    if not (ENV / 'pyvenv.cfg').is_file():
        venv.EnvBuilder(with_pip=True).create(ENV)
    exe = ENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    cmd = [str(exe), '-m', 'pip', 'install', '-r', str(ROOT / 'requirements.txt')]
    if args.dev:
        cmd += ['-r', str(ROOT / 'requirements-dev.txt')]
    subprocess.run(cmd, check=True, cwd=ROOT)
    print('O‘rnatildi. Boshlash:')
    print(f'  {exe.relative_to(ROOT)} scripts/start.py')


if __name__ == '__main__':
    main()
