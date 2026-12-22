import os, tempfile, unittest, sys
from pathlib import Path

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as root:
        os.environ['LOCALAPPDATA']=root
        suite=unittest.defaultTestLoader.discover(str(Path(__file__).parent))
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        import logging
        logging.shutdown()
        sys.exit(0 if result.wasSuccessful() else 1)
