# -*- coding: utf-8 -*-

from base_test import ParallelTestCase, acquire_resource, release_resource
import requests

from selenium.webdriver.common.by import By

from helper_reverse_proxy import Reverse_Proxy
from helper_func import get_Host_IP, startup


class TestReverseProxyEnv(ParallelTestCase):
    proxy = None
    host = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.port = acquire_resource("port")
        try:
            cls.host = get_Host_IP()
            host = 'http://' + cls.host
            host_port = host + ':' + cls.worker_port
            cls.proxy = Reverse_Proxy(sitename=host_port, port=cls.port)
            cls.proxy.start()
            cls.log_class("Starting Reverse Proxy Flask server with PROXY_SCRIPT_NAME")
            startup(
                cls,
                cls.py_version,
                {'config_calibre_dir': cls.temp_dir},
                host=host,
                port=cls.worker_port,
                app_dir=cls.app_dir,
                env={
                    "APP_MODE": "test",
                    "CALIBRE_PORT": cls.worker_port,
                    "PROXY_SCRIPT_NAME": "/cw",
                },
                lib_dest=cls.temp_dir,
                parameter=["-i", cls.host],
            )
        except Exception as e:
            cls._handle_setup_failure(e)
            raise

    @classmethod
    def tearDownClass(cls, **kwargs):
        cls.proxy.stop()
        cls.driver.get(f'http://{cls.host}:{cls.worker_port}')
        cls.stop_calibre_web()
        cls.driver.quit()
        cls.p.terminate()
        release_resource("port", cls.port)
        super().tearDownClass(no=True)

    def setUp(self):
        self.proxy.set_upstream_headers({})

    def tearDown(self):
        self.proxy.set_upstream_headers({})
        super().tearDown()

    # Starts calibre-web with PROXY_SCRIPT_NAME and verifies login through reverse proxy path
    # even when X-Script-Name is not supplied by the proxy.
    def test_proxy_env_script_name_login_without_script_header(self):
        self.proxy.set_upstream_headers({"X-Script-Name": None})
        login_page = requests.get(f"http://127.0.0.1:{self.port}/cw/login", timeout=10)
        self.assertEqual(200, login_page.status_code)
        self.assertIn('name="next" value="/cw/"', login_page.text)
        self.assertIn('/cw/static/css/style.css', login_page.text)

        self.driver.get(f"http://127.0.0.1:{self.port}/cw/logout")
        self.driver.get(f"http://127.0.0.1:{self.port}/cw/login")
        self.login("admin", "admin123")
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.assertTrue(self.check_element_on_page((By.NAME, "query")))
