# -*- coding: utf-8 -*-

from base_test import ParallelTestCase
from helper_func import startup
from selenium.webdriver.common.by import By


class TestKoboConfiguration(ParallelTestCase):
    dependency = ["jsonschema"]

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        try:
            startup(cls, cls.py_version, {'config_calibre_dir': cls.temp_dir},
                    port=cls.worker_port,
                    app_dir=cls.app_dir,
                    env={"APP_MODE": "test", "CALIBRE_PORT": cls.worker_port},
                    lib_dest=cls.temp_dir)
        except Exception as e:
            cls._handle_setup_failure(e)
            raise

    def test_rejected_kobo_configuration_restores_settings(self):
        self.fill_basic_config({'config_uploading': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

        self.fill_basic_config({'config_kobo_sync': 1, 'config_uploading': 0,
                                'config_kepubifypath': '/no-such-kepubify-dir'})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))

        self.driver.get(f'http://127.0.0.1:{self.worker_port}/me')
        self.assertTrue(self.check_element_on_page((By.ID, "user_submit")))
        self.assertFalse(self.driver.find_elements(By.ID, "config_create_kobo_token"))
        self.driver.get(f'http://127.0.0.1:{self.worker_port}/admin/user/1')
        self.assertTrue(self.check_element_on_page((By.ID, "user_submit")))
        self.assertFalse(self.driver.find_elements(By.ID, "config_create_kobo_token"))

        self.assertTrue(self.goto_page('basic_config'))
        self.assertFalse(self.check_element_on_page((By.ID, "config_kobo_sync")).is_selected())
        self.assertTrue(self.check_element_on_page((By.ID, "config_uploading")).is_selected())
        self.assertNotEqual('/no-such-kepubify-dir',
                            self.check_element_on_page((By.ID, "config_kepubifypath")).get_attribute('value'))

    def test_kobo_sync_limit_has_maximum_of_1000(self):
        self.fill_basic_config({'config_kobo_sync': 1, 'config_kobo_sync_limit': 1000})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

        self.assertTrue(self.goto_page('basic_config'))
        sync_limit_input = self.check_element_on_page((By.ID, "config_kobo_sync_limit"))
        self.assertEqual('1000', sync_limit_input.get_attribute('max'))
        self.assertEqual('1000', sync_limit_input.get_attribute('value'))
        self.fill_basic_config({'config_kobo_sync': 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
