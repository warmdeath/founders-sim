import sys

if sys.version_info < (3, 10):                 # before any import: older Pythons stop on the game's own code
    sys.exit("Founder's Sim needs Python 3.10 or newer; this is Python %d.%d.\n"
             "On a Mac: install it from python.org (see 'On a Mac' in README.md), then open a new terminal window." % sys.version_info[:2])

from .app import main  # noqa: E402

sys.exit(main())
