import sys

if sys.version_info < (3, 10):
    sys.exit("Python 3.10 이상이 필요합니다. 맥에서는 bash run.sh --help 를 실행하세요.")

from .cli import main

sys.exit(main())
