# -*- coding: utf-8 -*-

import unittest
from base_test import ParallelTestCase, acquire_resource, release_resource
import os
import time
import shutil
import re

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.common.exceptions import WebDriverException
from helper_func import kill_dead_cps, wait_for_reboot, copy_calibre_web_for_test
from subproc_wrapper import process_open
from config_test import base_path, BOOT_TIME
from helper_port_forward import SocketForwardServer


@unittest.skipIf(os.name=="nt", "Sockets are not available on Windows")
class TestSocket(ParallelTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        copy_calibre_web_for_test(cls.app_dir)
        shutil.copytree(os.path.join(base_path, 'Calibre_db'), cls.temp_dir, dirs_exist_ok=True)
        cls.port = acquire_resource("port")
        cls.driver = webdriver.Firefox()
        cls.driver.maximize_window()
        # startup function is not called, therefore direct print

    def setUp(self):
        os.chdir(base_path)
        try:
            os.remove(os.path.join(self.app_dir, 'app.db'))
        except Exception:
            pass

    @classmethod
    def tearDownClass(cls):
        # close the browser window
        os.chdir(base_path)
        kill_dead_cps(cls.worker_port)
        try:
            os.remove(os.path.join(cls.app_dir, 'app.db'))
        except Exception:
            pass
        cls.driver.quit()
        release_resource("port", cls.port)
        super().tearDownClass(no=True)

    def test_socket_communication(self):
        my_env = os.environ.copy()
        socket_file = os.path.join(self.app_dir, "socket_file.sock")
        my_env["CALIBRE_UNIX_SOCKET"] = socket_file
        my_env["APP_MODE"] = "test"
        # env = {"APP_MODE": "test", "CALIBRE_PORT": cls.worker_port},
        self.p = process_open([self.py_version, os.path.join(self.app_dir, u'cps.py')],
                              env=my_env,
                              quotes=[0, 1])
        time.sleep(BOOT_TIME)
        server = None
        try:
            # navigate to the application home page
            server = SocketForwardServer('localhost', int(self.port), socket_file)
            server.start()
            # Check server not reesponding on normal port
            try:
                error = ""
                wait_for_reboot(f"http://127.0.0.1:{self.port}")
                self.driver.get(f"http://127.0.0.1:{self.worker_port}")
            except WebDriverException as e:
                error = e.msg
            self.assertTrue(re.findall(r'Reached error page:\sabout:neterror\?e=connectionFailure', error))
            time.sleep(3)
            self.driver.get(f"http://127.0.0.1:{self.port}")
            self.check_element_on_page((By.ID, "username"))

            server.stop_server()
            server.join(timeout=5)

            # Check server not reesponding on forwarded socket port
            try:
                error = ""
                self.driver.get(f"http://127.0.0.1:{self.port}")
            except WebDriverException as e:
                error = e.msg
            self.assertTrue(re.findall(r'Reached error page:\sabout:neterror\?e=connectionFailure', error))

        finally:
            if server is not None:
                server.stop_server()
                if server.ident is not None:
                    server.join(timeout=5)
            self.p.terminate()      # stop calibre-web
            self.p.stdout.close()
            self.p.stderr.close()
            time.sleep(2)
            self.p.kill()
