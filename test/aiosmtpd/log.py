import logging, sys, os
from logging.handlers import RotatingFileHandler
from logging import StreamHandler
from config_test import base_path

LOG_NAME = 'aiosmtd'
OUTCOME_DIR = os.path.join(base_path, "outcome")

class Log(object):

    def __init__(self, log_name):
        self.log_name = log_name
        self.logger = logging.getLogger( self.log_name )
        self._remove_handlers()
        self._add_handler()
        self.logger.setLevel(logging.DEBUG)

    def _remove_handlers(self):
        for handler in self.logger.handlers:
            self.logger.removeHandler(handler)

    def _add_handler(self):
        try:            
            os.makedirs(OUTCOME_DIR, exist_ok=True)
            handler = RotatingFileHandler(
                os.path.join(OUTCOME_DIR, '%s.log' % self.log_name),
                maxBytes=10485760,
                backupCount=3,
                encoding="utf-8"
            )
            formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
        except IOError:
            self.logger.addHandler(StreamHandler(sys.stderr))

Log(LOG_NAME)