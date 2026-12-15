"""Start the MarkSec workbench standalone or with a Hub config."""
import sys


def main():
    if any(arg == "--config" or arg.startswith("--config=") for arg in sys.argv[1:]):
        from marksec.api.serve import main as serve
    else:
        from marksec.api.__main__ import main as serve
    serve()


if __name__ == "__main__":
    main()
