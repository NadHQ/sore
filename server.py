import sys
from pathlib import Path

from gunicorn.app.wsgiapp import run


def main():
    config_path = Path(__file__).resolve().parent / "gunicorn.conf.py"
    sys.argv = [
        "gunicorn",
        "--config",
        str(config_path),
        *sys.argv[1:],
        "config.wsgi:application",
    ]
    run()


if __name__ == "__main__":
    main()
