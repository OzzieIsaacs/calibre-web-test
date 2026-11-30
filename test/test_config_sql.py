import os
import sys
import tempfile
import unittest
from unittest.mock import patch

from cryptography.fernet import Fernet
from sqlalchemy import Column, Integer, String, create_engine, event, select
from sqlalchemy.orm import declarative_base, sessionmaker

from config_test import CALIBRE_WEB_PATH


class TestConfigSQL(unittest.TestCase):
    def test_load_does_not_flush_unrelated_changes(self):
        """Refreshing expired settings must not autoflush unrelated session changes.

        After committing settings, leave another ORM object dirty and change the
        in-memory configuration. Loading must restore the saved configuration
        without flushing the other object; its change remains pending until an
        explicit flush. A stable log path avoids the separate fallback commit.
        """
        sys.path.append(CALIBRE_WEB_PATH)
        from cps import cli_param, config_sql

        base = declarative_base()

        class OtherSetting(base):
            __tablename__ = 'other_settings'
            id = Column(Integer, primary_key=True)
            value = Column(String)

        with tempfile.TemporaryDirectory() as temp_dir:
            engine = create_engine('sqlite://')
            self.addCleanup(engine.dispose)
            config_sql._Base.metadata.create_all(engine)
            base.metadata.create_all(engine)
            session = sessionmaker(bind=engine)()
            self.addCleanup(session.close)
            settings = config_sql._Settings()
            logfile = os.path.join(temp_dir, 'calibre-web.log')
            settings.config_logfile = logfile
            settings.config_kobo_sync = False
            other = OtherSetting(value='saved')
            session.add_all([settings, other])
            session.commit()

            other = session.query(OtherSetting).one()
            other.value = 'pending'
            config = config_sql.ConfigSQL()
            config._session = session
            config._settings = settings
            config._fernet = Fernet(Fernet.generate_key())
            config.config_kobo_sync = True
            flushes = []
            event.listen(session, 'before_flush', lambda *args: flushes.append(True))

            with patch.object(cli_param, 'logpath', ''), \
                    patch.dict(os.environ, {'FLASK_DEBUG': ''}), \
                    patch.object(config_sql.logger, 'setup', return_value=logfile):
                config.load()

            self.assertFalse(config.config_kobo_sync)
            self.assertEqual([], flushes)
            self.assertIn(other, session.dirty)
            self.assertEqual('pending', other.value)
            with session.no_autoflush:
                self.assertEqual('saved', session.execute(select(OtherSetting.value)).scalar_one())
            session.flush()
            self.assertEqual('pending', session.execute(select(OtherSetting.value)).scalar_one())
