# -*- coding: utf-8 -*-

from base_test import ParallelTestCase, acquire_resource, release_resource
import socket
import time
import re
import os
import shutil
import requests

from selenium.webdriver.common.by import By
from config_test import base_path, BOOT_TIME
from helper_func import startup, get_Host_IP, wait_for_reboot
from helper_ldap import LDAP_AUTH_UNAUTH, TestLDAPServer


class TestLdapLogin(ParallelTestCase):

    kobo_adress = None
    if os.name == 'nt':
        dependency = ["local|LDAP_WHL|python-ldap", "jsonschema", "Flask-SimpleLDAP"]
    else:
        dependency = ["Flask-SimpleLDAP", "python-ldap", "jsonschema"]

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.port = acquire_resource("port")
        try:
            cls.server = TestLDAPServer(config=4, port=int(cls.port), encrypt=None)
            cls.server.start()
            startup(cls, cls.py_version, {'config_calibre_dir':cls.temp_dir,
                                          'config_embed_metadata': 0,
                                          'config_login_type':'Use LDAP Authentication'},
                    port=cls.worker_port,
                    app_dir=cls.app_dir,
                    env={"APP_MODE": "test", "CALIBRE_PORT": cls.worker_port},
                    lib_dest=cls.temp_dir)
            cls.server.stopListen()
        except Exception as e:
            cls.log_class(str(e))
            cls.driver.quit()
            cls.p.terminate()

    @classmethod
    def tearDownClass(cls):
        cls.server.stop_LdapServer()
        release_resource("port", cls.port)
        shutil.rmtree(os.path.join(cls.app_dir, 'files'), ignore_errors=True)
        super().tearDownClass()

    @classmethod
    def tearDown(cls):
        try:
            cls.server.stopListen()
        except Exception as e:
            cls.log_class(str(e))
        if not cls.check_user_logged_in('admin'):
            try:
                cls.driver.get("http://127.0.0.1:{}".format(cls.worker_port))
            except:
                pass

    def inital_sync(self, kobo_adress):
        # generate payload for auth request
        try:
            payload = {
                "AffiliateName": "Kobo",
                "AppVersion": "4.19.14123",
                "ClientKey": "MDAwMDAwMDAtMDAwMC0wMDAwLTAwMDAtMDAwMDAwMDAwMzc1",
                "DeviceId": "lnez00rs6cox274bx8c97kyr67ga3tnn0c1745tbjd9rmsmcywxmmcrw2zcayu6d",
                "PlatformId": "00000000-0000-0000-0000-000000000375",
                "UserKey": "12345678-9012-abcd-efgh-a7b6c0d8e7f2"
            }
            r = requests.post(kobo_adress+'/v1/auth/device', json=payload, timeout=10)
            self.assertEqual(r.status_code, 200)
            # request init request to get metadata format
            header = {
                'Authorization': 'Bearer ' + r.json()['AccessToken'],
                'Content-Type': 'application/json'
            }
            session = requests.session()
            r = session.get(kobo_adress+'/v1/initialization', headers=header, timeout=10)
            self.assertEqual(r.status_code, 200)
            params = {'Filter': 'All', 'DownloadUrlFilter': 'Generic,Android', 'PrioritizeRecentReads':'true'}
            r = session.get(self.kobo_adress+'/v1/library/sync', params=params, timeout=10)
            self.assertEqual(r.status_code, 200)
            # syncToken = {'x-kobo-synctoken': r.headers['x-kobo-synctoken']}
            Item1 = {'Type': 'ProductRevisionTagItem', 'RevisionId':'8f1b72c1-e9a4-4212-b538-8e4f4837d201'}
            r = session.post(self.kobo_adress + '/v1/library/tags', json={'Name': 'Success', 'Items': [Item1]}, timeout=10)
            self.assertEqual(201, r.status_code)
        except Exception as e:
            self.log(str(e))
        session.close()

    def test_invalid_LDAP(self):
        # set to default
        self.fill_basic_config({'config_ldap_provider_url': 'example.org',
                                'config_ldap_port': '389',
                                'config_ldap_dn': 'dc=example,dc=org',
                                'config_ldap_authentication' : 'Simple',
                                'config_ldap_serv_username': 'cn=admin,dc=example,dc=org',
                                'config_ldap_serv_password_e': '1',
                                'config_ldap_user_object': 'uid=%s',
                                'config_ldap_group_object_filter': '(&(objectclass=posixGroup)(cn=%s))',
                                'config_ldap_openldap': 1,
                                'config_ldap_encryption': 'None',
                                'config_ldap_group_name': 'calibreweb',
                                'config_ldap_group_members_field': 'memberUid'
                                })
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # leave hostname empty and password empty
        self.fill_basic_config({'config_ldap_provider_url':''})
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('LDAP Provider' in message.text)
        # leave administrator empty
        self.fill_basic_config({'config_ldap_provider_url': '127.0.0.1', 'config_ldap_serv_username': ''})
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('Password' in message.text)
        # leave administrator empty and change to Unauthenticated
        self.fill_basic_config({'config_ldap_authentication': 'Unauthenticated'})
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('Service Account' in message.text)
        # leave administrator empty and change to Unauthenticated
        self.fill_basic_config({'config_ldap_authentication': 'Anonymous'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        message= self.check_element_on_page((By.ID, "flash_success"))
        self.fill_basic_config({'config_ldap_authentication': 'Simple',
                                'config_ldap_serv_username': 'cn=root,dc=calibreweb,dc=com'})
        # it can't be assured that password is empty if other tests run before
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        #message= self.check_element_on_page((By.ID, "flash_danger"))
        #self.assertTrue(message)
        #self.assertTrue('Service Account' in message.text)
        # leave DN empty
        self.fill_basic_config({'config_ldap_serv_password_e': 'secret', 'config_ldap_dn': ''})
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('DN' in message.text)
        # leave user object empty
        self.fill_basic_config({'config_ldap_dn': 'ou=people,dc=calibreweb,dc=com', 'config_ldap_user_object': ''})
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('User Object' in message.text)
        # leave user object without %s
        self.fill_basic_config({'config_ldap_user_object': '(&(objectClass=person)(uid=seven))'})
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('%s' in message.text)
        # leave user object with unequal praenthesis
        self.fill_basic_config({'config_ldap_user_object': '(&(objectClass=person)(uid=%s)'})
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('Parenthesis' in message.text)
        # leave groupOject filter without %s
        self.fill_basic_config({'config_ldap_user_object': '(&(objectClass=person)(uid=%s))',
                                'config_ldap_group_object_filter': '(&(objectClass=groupofnames)(group=cps))'})
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('%s' in message.text)
        # leave groupObject filter unequal praenthesis
        self.fill_basic_config({'config_ldap_group_object_filter': '(&(objectClass=groupofnames)(group=%s)'})
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('Parenthesis' in message.text)
        self.fill_basic_config({'config_ldap_group_object_filter': '(&(objectClass=groupofnames)(group=%s))'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.fill_basic_config({'config_ldap_encryption': 'SSL'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.fill_basic_config({'config_ldap_cacert_path': 'nofile'})
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('Location is not Valid' in message.text)
        self.fill_basic_config({'config_ldap_cacert_path': '', 'config_ldap_cert_path': 'nofile'})
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('Location is not Valid' in message.text)
        self.fill_basic_config({'config_ldap_cert_path': '', 'config_ldap_key_path': 'nofile'})
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('Location is not Valid' in message.text)
        self.fill_basic_config({'config_ldap_cacert_path': '',
                                'config_ldap_key_path': '',
                                'config_ldap_cert_path': ''})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.fill_basic_config({'config_ldap_encryption': 'None'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

    def test_LDAP_fallback_Login(self):
        self.logout()
        self.login("admin", "admin123")
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))

    def test_LDAP_login(self):
        # configure ldap correct
        self.fill_basic_config({'config_ldap_provider_url': '127.0.0.1',
                                'config_ldap_port': self.port,
                                'config_ldap_authentication': 'Simple',
                                'config_ldap_dn': 'ou=people,dc=calibreweb,dc=com',
                                'config_ldap_serv_username': 'cn=root,dc=calibreweb,dc=com',
                                'config_ldap_serv_password_e': 'secret',
                                'config_ldap_user_object': '(uid=%s)',
                                'config_ldap_group_object_filter': '',
                                'config_ldap_openldap': 1
                                })
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # create new user
        # give user password different form ldap
        self.create_user('user0',{'email':'user0@exi.com','password':'123AbC*!'})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # logout
        self.logout()
        # try login -> LDAP not reachable
        self.login('user0','terces')
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('LDAP Server' in message.text)
        # start ldap
        self.server.relisten(config=1, port=int(self.port), encrypt=None)
        # try login, wrong password
        self.login('user0', 'terce')
        message= self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        # login
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # logout
        self.logout()
        # try login fallback password -> fail
        self.login('user0', '123AbC*!')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))

        #login as admin
        self.login('admin','admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        # delete user
        self.edit_user('user0', {'delete': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # logout
        self.logout()
        # try login LDAP password -> fail
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))

        # stop ldap
        self.server.stopListen()
        self.login('admin','admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))

    def test_LDAP_import_memberfield(self):
        self.fill_basic_config({'config_ldap_provider_url': '127.0.0.1',
                                'config_ldap_port': self.port,
                                'config_ldap_authentication': 'Simple',
                                'config_ldap_dn': 'dc=calibreweb,dc=com',
                                'config_ldap_serv_username': 'cn=root,dc=calibreweb,dc=com',
                                'config_ldap_serv_password_e': 'secret',
                                'config_ldap_user_object': '(sAMAccountName=%s)',
                                'config_ldap_group_object_filter': '(& (objectclass=groupofnames)(cn=%s))',
                                'config_ldap_openldap': 1,
                                'config_ldap_encryption': 'None',
                                'config_ldap_group_members_field': 'member',
                                'config_ldap_group_name': 'cps'
                                })
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # stop/start ldap with missing user, wrong entry (no uid field, wrong dn field)
        self.server.relisten(config=5, port=int(self.port), encrypt=None)
        # start import -> error
        self.goto_page('admin_setup')
        imprt = self.check_element_on_page((By.ID, "import_ldap_users"))
        self.assertTrue(imprt)
        imprt.click()
        time.sleep(3)
        self.assertTrue('0 User' in self.check_element_on_page((By.ID, "DialogContent")).text)
        self.check_element_on_page((By.ID, "DialogFinished")).click()
        time.sleep(2)
        self.fill_basic_config({'ldap_import_user_filter': 'Custom Filter',
                                'config_ldap_member_user_object':'member'})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        self.fill_basic_config({'ldap_import_user_filter': 'Custom Filter',
                                'config_ldap_member_user_object': 'member=((%s)'})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        self.fill_basic_config({'ldap_import_user_filter': 'Custom Filter',
                                'config_ldap_member_user_object': 'cn=%s'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

        # start import -> success
        self.goto_page('admin_setup')
        imprt = self.check_element_on_page((By.ID, "import_ldap_users"))
        self.assertTrue(imprt)
        imprt.click()
        time.sleep(3)
        self.assertTrue('2 User Successfully Imported' in self.check_element_on_page((By.ID, "DialogContent")).text)
        self.check_element_on_page((By.ID, "DialogFinished")).click()
        time.sleep(2)
        # Check email adresses are correct imported
        User1rights = self.get_user_settings('user12')
        self.assertEqual(User1rights['kindle_mail'],'user12@gamma.org')
        self.assertEqual(User1rights['email'], 'user12@beta.com')
        self.edit_user('user12', {'delete': 1})
        User2rights = self.get_user_settings('user99')
        self.assertEqual(User2rights['email'], 'no_user@thata.org')
        self.edit_user('user99', {'delete': 1})
        # stop ldap
        self.server.stopListen()


    def test_LDAP_import(self):
        # configure LDAP
        # ToDo: configuration of different authentication settings
        self.fill_basic_config({'config_ldap_provider_url': '127.0.0.1',
                                'config_ldap_port': self.port,
                                'config_ldap_authentication': 'Simple',
                                'config_ldap_dn': 'dc=calibreweb,dc=com',
                                'config_ldap_serv_username': 'cn=root,dc=calibreweb,dc=com',
                                'config_ldap_serv_password_e': 'secret',
                                'config_ldap_user_object': '(uid=%s)',
                                'config_ldap_group_object_filter': '',
                                'config_ldap_openldap': 1,
                                'config_ldap_encryption': 'None'
                                })
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # change user create template
        self.fill_view_config({'show_16384': 0,'show_2': 0,'show_16': 0, 'show_8192': 0, 'show_256': 0,
                               'download_role': 1, 'edit_role':1, 'delete_role':1, 'passwd_role':1})
        # start import
        self.goto_page('admin_setup')
        imprt = self.check_element_on_page((By.ID, "import_ldap_users"))
        self.assertTrue(imprt)
        imprt.click()
        # ldap not reachable
        time.sleep(3)
        self.assertTrue('Error:' in self.check_element_on_page((By.ID, "DialogContent")).text)
        self.check_element_on_page((By.ID, "DialogFinished")).click()
        time.sleep(2)
        # start ldap with no groups
        self.server.relisten(config=1, port=int(self.port), encrypt=None)
        # print('new setup config 1')
        time.sleep(3)
        # start import -> no user found
        self.goto_page('admin_setup')
        imprt = self.check_element_on_page((By.ID, "import_ldap_users"))
        self.assertTrue(imprt)
        imprt.click()
        time.sleep(3)
        self.assertTrue('not all' in self.check_element_on_page((By.ID, "DialogContent")).text)
        self.check_element_on_page((By.ID, "DialogFinished")).click()
        time.sleep(2)
        # stop/start ldap with groupofnames, 1 email adress, wrong group name, member name
        self.server.relisten(config=2, port=int(self.port), encrypt=None)
        # print('new setup config 2')
        time.sleep(5)
        self.fill_basic_config({'config_ldap_group_object_filter': '(& (objectclass=groupofnames)(cn=%s))',
                                'config_ldap_group_name':'cbs','config_ldap_group_members_field':'memper'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.goto_page('admin_setup')
        imprt = self.check_element_on_page((By.ID, "import_ldap_users"))
        self.assertTrue(imprt)
        imprt.click()
        time.sleep(3)
        self.assertTrue('No user' in self.check_element_on_page((By.ID, "DialogContent")).text)
        self.check_element_on_page((By.ID, "DialogFinished")).click()
        time.sleep(2)
        # setup wrong group name
        self.fill_basic_config({'config_ldap_group_name':'cbs','config_ldap_group_members_field':'member'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.goto_page('admin_setup')
        imprt = self.check_element_on_page((By.ID, "import_ldap_users"))
        self.assertTrue(imprt)
        imprt.click()
        time.sleep(3)
        self.assertTrue('No user' in self.check_element_on_page((By.ID, "DialogContent")).text)
        self.check_element_on_page((By.ID, "DialogFinished")).click()
        time.sleep(3)
        # start import -> all user imported
        self.fill_basic_config({'config_ldap_group_name':'cps','config_ldap_group_members_field':'member'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.goto_page('admin_setup')
        imprt = self.check_element_on_page((By.ID, "import_ldap_users"))
        self.assertTrue(imprt)
        imprt.click()
        time.sleep(3)
        self.assertTrue('Successfully Imported' in self.check_element_on_page((By.ID, "DialogContent")).text)
        self.check_element_on_page((By.ID, "DialogFinished")).click()
        time.sleep(2)

        userlist = self.get_user_list()
        self.assertEqual(len(userlist), 5)
        users = ['执一','Mümmy 7', "Dot.to", "us@er13"]
        self.assertTrue(all(elem in userlist for elem in users))

        # check access right of user match template access rights
        rights = self.get_user_settings('执一')
        self.assertEqual(rights['show_16384'],0)
        self.assertEqual(rights['show_2'],0)
        self.assertEqual(rights['show_16'], 0)
        self.assertEqual(rights['show_8192'], 0)
        self.assertEqual(rights['show_256'], 0)
        self.assertEqual(rights['download_role'], 1)
        self.assertEqual(rights['edit_role'], 1)
        self.assertEqual(rights['delete_role'], 1)
        self.assertEqual(rights['passwd_role'], 1)
        self.assertEqual(rights['upload_role'], None)
        self.assertEqual(rights['edit_shelf_role'], 0)
        self.assertEqual(rights['show_4'], 1)
        self.assertEqual(rights['show_4096'], 1)
        self.assertEqual(rights['email'], 'onny@beta.org')
        self.assertEqual(rights['kindle_mail'], '')

        self.logout()
        # try login LDAP password
        self.login('执一', 'eekretsay')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()
        self.login('admin','admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))

        # change one user visibility and do reimport of users
        self.edit_user('执一', {'show_256':0,'show_16':1,'passwd_role':0})
        self.goto_page('admin_setup')
        imprt = self.check_element_on_page((By.ID, "import_ldap_users"))
        self.assertTrue(imprt)
        imprt.click()
        time.sleep(3)
        self.assertTrue('0 User' in self.check_element_on_page((By.ID, "DialogContent")).text)
        self.check_element_on_page((By.ID, "DialogFinished")).click()
        time.sleep(2)
        # check access right of user still match changed rights
        rights = self.get_user_settings('执一')
        self.assertEqual(rights['show_256'],0)
        self.assertEqual(rights['show_16'], 1)
        self.assertEqual(rights['show_4096'], 1)
        self.assertEqual(rights['passwd_role'], 0)
        self.assertEqual(rights['upload_role'], None)

        self.edit_user('Mümmy 7', {'delete': 1})
        self.edit_user('执一', {'delete': 1})
        self.edit_user('Dot.to', {'delete': 1})
        self.edit_user('us@er13', {'delete': 1})
        # stop/start ldap with poxixusergroup, no email, 2 email adresses
        # print('new setup config 3')
        self.server.relisten(config=3, port=int(self.port), encrypt=None)
        time.sleep(3)
        self.fill_basic_config({'config_ldap_group_object_filter': '(& (objectclass=posixGroup)(cn=%s))',
                                'config_ldap_group_name':'cps','config_ldap_group_members_field':'memberuid'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # start import -> all user imported
        self.goto_page('admin_setup')
        imprt = self.check_element_on_page((By.ID, "import_ldap_users"))
        self.assertTrue(imprt)
        imprt.click()
        time.sleep(3)
        self.assertTrue('Successfully Imported' in self.check_element_on_page((By.ID, "DialogContent")).text)
        self.check_element_on_page((By.ID, "DialogFinished")).click()
        time.sleep(2)
        # Check email adresses are correct imported
        User1rights = self.get_user_settings('user01')
        self.assertEqual(User1rights['kindle_mail'],'user01@gamma.org')
        self.assertEqual(User1rights['email'], 'user01@beta.com')
        User2rights = self.get_user_settings('user12')
        self.assertEqual(User2rights['email'],'user12@email.com')
        self.assertEqual(User2rights['kindle_mail'], '')
        self.edit_user('user01', {'delete': 1})
        self.edit_user('user12', {'delete': 1})

        # stop/start ldap with missing user, wrong entry (no uid field, wrong dn field)
        self.server.relisten(config=4, port=int(self.port), encrypt=None)
        # print('new setup config 4')
        self.fill_basic_config({'config_ldap_group_object_filter': '(& (objectclass=groupofnames)(cn=%s))',
                                'config_ldap_group_members_field':'member'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # start import -> error
        self.goto_page('admin_setup')
        imprt = self.check_element_on_page((By.ID, "import_ldap_users"))
        self.assertTrue(imprt)
        imprt.click()
        time.sleep(3)
        self.assertTrue('One LDAP User' in self.check_element_on_page((By.ID, "DialogContent")).text)
        self.check_element_on_page((By.ID, "DialogFinished")).click()
        time.sleep(2)
        User1rights = self.get_user_settings('user122')
        self.assertEqual(User1rights['email'], 'user122@email.com')

        # connect with wrong encryption
        self.fill_basic_config({'config_ldap_encryption':'SSL'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.goto_page('admin_setup')
        imprt = self.check_element_on_page((By.ID, "import_ldap_users"))
        self.assertTrue(imprt)
        imprt.click()
        time.sleep(3)
        self.assertTrue('Error:' in self.check_element_on_page((By.ID, "DialogContent")).text)
        self.check_element_on_page((By.ID, "DialogFinished")).click()
        time.sleep(2)
        self.edit_user('user0', {'delete': 1})

        # connect with wrong encryption
        self.fill_basic_config({'config_ldap_openldap':0,'config_ldap_encryption':'None'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.goto_page('admin_setup')
        imprt = self.check_element_on_page((By.ID, "import_ldap_users"))
        self.assertTrue(imprt)
        imprt.click()
        time.sleep(3)
        # This time OpenLDAP config has no influence
        self.assertTrue('One LDAP User' in self.check_element_on_page((By.ID, "DialogContent")).text)
        self.check_element_on_page((By.ID, "DialogFinished")).click()
        time.sleep(2)

    def test_LDAP_SSL(self):
        # configure ssl LDAP
        self.fill_basic_config({'config_ldap_provider_url': '127.0.0.1',
                                'config_ldap_port': self.port,
                                'config_ldap_authentication': 'Simple',
                                'config_ldap_dn': 'ou=people,dc=calibreweb,dc=com',
                                'config_ldap_serv_username': 'cn=root,dc=calibreweb,dc=com',
                                'config_ldap_serv_password_e': 'secret',
                                'config_ldap_user_object': '(uid=%s)',
                                'config_ldap_group_object_filter': '',
                                'config_ldap_openldap': 1,
                                'config_ldap_encryption': 'SSL'
                                })
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        # create new user
        # give user password different form ldap
        self.create_user('user0',{'email':'user0@exi.com','password':'1235AbC*!'})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # start SSl LDAP
        self.server.relisten(config=1, port=int(self.port), encrypt="SSL")
        # logout
        self.logout()
        # login as LDAP user
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # logout
        self.logout()
        # login as admin
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        # configure nonssl LDAP
        self.fill_basic_config({'config_ldap_encryption': 'None'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        # logout
        self.logout()
        # try login -> not reachable
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        # login admin
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        self.edit_user('user0', {'delete': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

    # if this test isn't running anymore delete all certificate files and regenerate them
    # @unittest.skip('Unknown how to test certificate')
    def test_LDAP_SSL_CERTIFICATE(self):
        shutil.rmtree(os.path.join(self.app_dir, 'files'), ignore_errors=True)
        os.makedirs(os.path.join(self.app_dir, 'files'))
        for f in ['ca.cert.pem', 'client.crt', 'client.key']:
            dest = os.path.join(self.app_dir, 'files', f)
            src = os.path.join(base_path, 'files', f)
            shutil.copy(src, dest)

        real_ca_file = os.path.join(self.app_dir, 'files', 'ca.cert.pem')
        real_cert_file = os.path.join(self.app_dir, 'files', 'client.crt')
        real_key_file = os.path.join(self.app_dir, 'files', 'client.key')

        # configure ssl LDAP
        self.fill_basic_config({'config_ldap_provider_url': socket.gethostname(),
                                'config_ldap_port': self.port,
                                'config_ldap_authentication': 'Simple',
                                'config_ldap_dn': 'ou=people,dc=calibreweb,dc=com',
                                'config_ldap_serv_username': 'cn=root,dc=calibreweb,dc=com',
                                'config_ldap_serv_password_e': 'secret',
                                'config_ldap_user_object': '(uid=%s)',
                                'config_ldap_group_object_filter': '',
                                'config_ldap_openldap': 1,
                                'config_ldap_encryption': 'SSL',
                                'config_ldap_cacert_path': real_ca_file,
                                'config_ldap_cert_path': real_cert_file,
                                'config_ldap_key_path': real_key_file
                                })
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # create new user
        # give user password different form ldap
        self.create_user('user0',{'email':'user0@exi.com','password':'1235AbC*!'})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # start SSl LDAP
        self.server.relisten(config=1, port=int(self.port), encrypt="SSL", validate=True)
        # logout
        self.logout()
        # login as LDAP user
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # logout
        self.logout()
        # login as admin
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        # configure no certificate LDAP
        self.fill_basic_config({'config_ldap_cacert_path': '',
                                'config_ldap_key_path': '',
                                'config_ldap_cert_path': ''})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        # logout
        self.logout()
        # try login -> not reachable
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        # login admin
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        self.edit_user('user0', {'delete': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # stop ldap
        self.server.stopListen()
        os.unlink(real_ca_file)
        os.unlink(real_cert_file)
        os.unlink(real_key_file)

    def test_LDAP_STARTTLS(self):
        # configure LDAP STARTTLS
        self.fill_basic_config({'config_ldap_provider_url': '127.0.0.1',
                                'config_ldap_port': self.port,
                                'config_ldap_authentication': 'Simple',
                                'config_ldap_dn': 'ou=people,dc=calibreweb,dc=com',
                                'config_ldap_serv_username': 'cn=root,dc=calibreweb,dc=com',
                                'config_ldap_serv_password_e': 'secret',
                                'config_ldap_user_object': '(uid=%s)',
                                'config_ldap_group_object_filter': '',
                                'config_ldap_openldap': 1,
                                'config_ldap_encryption': 'TLS'
                                })
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # create user
        self.create_user('user0',{'email':'user0@exi.com','password':'1236AbC*!'})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # start SSl LDAP
        self.server.relisten(config=1, port=int(self.port), encrypt="TLS")
        # logout
        self.logout()
        # login as LDAP user
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # logout
        self.logout()
        # login as admin
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        # configure nonssl LDAP
        self.fill_basic_config({'config_ldap_encryption': 'None'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        # logout
        self.logout()
        # try login -> not reachable
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        # login admin
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        # configure ssl LDAP
        self.fill_basic_config({'config_ldap_encryption': 'SSL'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # logout
        self.logout()
        # try login -> not reachable
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        # try login without openLDAP config
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        self.fill_basic_config({'config_ldap_encryption': 'TLS','config_ldap_openldap':0})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.logout()
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))

        # check login with wrong user object string
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        self.fill_basic_config({'config_ldap_user_object': 'uis%s','config_ldap_openldap':1})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))

        # check login with wrong dn string
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        self.fill_basic_config({'config_ldap_user_object': 'uis=%s',
                                'config_ldap_dn':'ou=people,dc=calibrweb,dc=com'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.logout()
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))

        # check login with wrong admins password
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        self.fill_basic_config({'config_ldap_serv_password_e': 'sercet',
                                'config_ldap_dn':'ou=people,dc=calibreweb,dc=com'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.logout()
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))

        # check login with wrong admins name
        # ToDo:
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        self.fill_basic_config({'config_ldap_serv_password_e': 'secret',
                                'config_ldap_serv_username':'cn=rot,dc=calibreweb,dc=com'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.logout()
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))

        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        self.edit_user('user0', {'delete': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

    def test_ldap_about(self):
        self.assertTrue(self.goto_page('nav_about'))

    def test_ldap_authentication(self):
        self.fill_basic_config({'config_ldap_provider_url': '127.0.0.1',
                                'config_ldap_port': self.port,
                                'config_ldap_authentication': 'Anonymous',
                                'config_ldap_dn': 'ou=people,dc=calibreweb,dc=com',
                                'config_ldap_user_object': 'uid=%s',
                                'config_ldap_group_object_filter': '',
                                'config_ldap_openldap': 1,
                                'config_ldap_encryption': 'None'
                                })
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # create user
        self.create_user('user0',{'email':'user0@exi.com','password':'1236AbC*!'})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

        self.server.relisten(config=1, port=int(self.port), encrypt=None, auth=0)
        # logout
        self.logout()
        # login as LDAP user
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # logout
        self.logout()

        # Change server to min unauthenticated
        self.server.relisten(config=1, port=int(self.port), encrypt=None, auth=1)
        # login as LDAP user
        self.login('user0', 'terces')
        message=self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('admin login' in message.text)
        # login as admin
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        # change config to Unauthenticated
        self.fill_basic_config({'config_ldap_authentication': 'Unauthenticated',
                                'config_ldap_serv_username': 'cn=root,dc=calibreweb,dc=com'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # logout
        self.logout()
        # login as LDAP user
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # logout
        self.logout()
        # Change server to min authenticate
        self.server.relisten(config=1, port=int(self.port), encrypt=None, auth=2)

        # login as LDAP user
        self.login('user0', 'terces')
        message = self.check_element_on_page((By.ID, "flash_danger"))
        self.assertTrue(message)
        self.assertTrue('admin login' in message.text)
        # login as admin

        # login as admin
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        # change config to Unauthenticated
        self.fill_basic_config({'config_ldap_authentication': 'Simple',
                                'config_ldap_serv_password_e': 'secret'})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()
        # login as LDAP user
        self.login('user0', 'terces')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()
        # login as admin
        self.login('admin', 'admin123')
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        self.edit_user('user0', {'delete': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

    def test_ldap_opds_rejects_empty_password_with_unauthenticated_bind(self):
        self.fill_basic_config({'config_ldap_provider_url': '127.0.0.1',
                                'config_ldap_port': self.port,
                                'config_ldap_authentication': 'Simple',
                                'config_ldap_dn': 'ou=people,dc=calibreweb,dc=com',
                                'config_ldap_serv_username': 'cn=root,dc=calibreweb,dc=com',
                                'config_ldap_serv_password_e': 'secret',
                                'config_ldap_user_object': '(uid=%s)',
                                'config_ldap_group_object_filter': '',
                                'config_ldap_openldap': 1,
                                'config_anonbrowse': 0})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.server.relisten(config=1, port=int(self.port), encrypt=None, auth=LDAP_AUTH_UNAUTH)

        self.create_user('user0', {'email': 'user0@example.com', 'password': '1234AbC*!',
                                   'download_role': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        try:
            self.logout()
            host = 'http://127.0.0.1:{}'.format(self.worker_port)
            valid = ('user0', 'terces')
            r = requests.get(host + '/opds', auth=valid, timeout=5)
            self.assertEqual(200, r.status_code)
            index = self.get_opds_index(r.text)
            r = requests.get(host + index['Recently added Books']['link'], auth=valid, timeout=5)
            self.assertEqual(200, r.status_code)
            books = self.get_opds_feed(r.text)['elements']
            self.assertTrue(books)
            download = host + books[0]['download']
            r = requests.get(download, auth=valid, timeout=15)
            self.assertEqual(200, r.status_code)
            self.assertTrue(r.content)

            for url in (host + '/opds', host + index['Recently added Books']['link'], download):
                for auth in (('user0', ''), ('user0', 'wrong'), ('nosuchuser', ''), None):
                    r = requests.get(url, auth=auth, timeout=15)
                    self.assertEqual(401, r.status_code, "Unexpected response for {} with {}".format(url, auth))
        finally:
            self.login('admin', 'admin123')
            self.edit_user('user0', {'delete': 1})
            self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

    def test_ldap_opds_download_book(self):
        self.fill_basic_config({'config_ldap_provider_url': '127.0.0.1',
                                'config_ldap_port': self.port,
                                'config_ldap_authentication': 'Simple',
                                'config_ldap_dn': 'ou=people,dc=calibreweb,dc=com',
                                'config_ldap_serv_username': 'cn=root,dc=calibreweb,dc=com',
                                'config_ldap_serv_password_e': 'secret',
                                'config_ldap_user_object': '(uid=%s)',
                                'config_ldap_group_object_filter': '',
                                'config_ldap_openldap': 1
                                })
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.edit_user('admin', {'download_role': 0})
        time.sleep(3)
        # start ldap
        self.server.relisten(config=2, port=int(self.port), encrypt=None)
        # create new user
        self.create_user('执一',{'email':'use10@oxi.com','password':'1234AbC*!', 'download_role': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()

        r = requests.get('http://127.0.0.1:{}/opds'.format(self.worker_port), auth=('admin', 'admin123'), timeout=5)
        self.assertEqual(401, r.status_code)
        # try to login with wrong password for user
        r = requests.get('http://127.0.0.1:{}/opds'.format(self.worker_port), auth=('执一'.encode('utf-8'), 'wrong'), timeout=5)
        self.assertEqual(401, r.status_code)
        # login user and check content
        r = requests.get('http://127.0.0.1:{}/opds'.format(self.worker_port), auth=('执一'.encode('utf-8'), 'eekretsay'), timeout=5)
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get('http://127.0.0.1:{}'.format(self.worker_port) + elements['Recently added Books']['link'],
                         auth=('执一'.encode('utf-8'), 'eekretsay'), timeout=5)
        entries = self.get_opds_feed(r.text)
        # check download book
        r = requests.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['download'],
                         auth=('执一'.encode('utf-8'), 'eekretsay'), timeout=15)
        self.assertEqual(len(r.content), 28590)
        self.assertEqual(r.headers['Content-Type'], 'application/pdf')

        # create cookies by logging in to admin account and try to download book again
        req_session = requests.session()
        payload = {'username': 'admin', 'password': 'admin123', 'submit': "", 'next': "/", "remember_me": "on"}
        req_session.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload, timeout=5)
        # admin is logged in via cookies, admin is not allowed to download, no auth credentials provided
        r = req_session.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['download'], timeout=15)
        self.assertEqual(401, r.status_code)
        # admin is logged in via cookies, admin is not allowed to download, auth credentials for user provided
        # download success
        r = req_session.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['download'],
                            auth=('执一'.encode('utf-8'), 'eekretsay'), timeout=15)
        self.assertEqual(200, r.status_code)

        # logout admin account, cookies now invalid,
        # now login is done via not existing basic header, means no login, guest account is deactivated
        req_session.get('http://127.0.0.1:{}/logout'.format(self.worker_port), timeout=5)
        r = req_session.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['download'], timeout=15)
        self.assertEqual(401, r.status_code)
        # auth credentials for user provided, invalid cookies
        r = req_session.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['download'],
                            auth=('执一'.encode('utf-8'), 'eekretsay'), timeout=15)
        self.assertEqual(200, r.status_code)
        # Close session, delete cookies
        req_session.close()

        # login admin and remove download role from 执一
        self.login("admin", "admin123")
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        self.edit_user('执一', {'download_role': 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()
        # try to download book without download rights
        r = requests.get('http://127.0.0.1:{}'.format(self.worker_port)+ entries['elements'][0]['download'],
                         auth=('执一'.encode('utf-8'), 'terces'), timeout=15)
        self.assertEqual(401, r.status_code)
        # stop ldap
        self.server.stopListen()
        time.sleep(3)
        # try to login without ldap reachable
        r = requests.get('http://127.0.0.1:{}/opds'.format(self.worker_port), auth=('执一'.encode('utf-8'), 'eekretsay'), timeout=5)
        self.assertEqual(401, r.status_code)
        # user is logged in via cookies, admin is not allowed to download
        r = req_session.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['download'], timeout=15)
        self.assertEqual(401, r.status_code)

        # login admin and delete user0
        self.login("admin", "admin123")
        self.edit_user('执一', {'delete': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

    def test_ldap_opds_anonymous(self):
        self.fill_basic_config({'config_ldap_provider_url': '127.0.0.1',
                                'config_ldap_port': self.port,
                                'config_ldap_authentication': 'Simple',
                                'config_ldap_dn': 'ou=people,dc=calibreweb,dc=com',
                                'config_ldap_serv_username': 'cn=root,dc=calibreweb,dc=com',
                                'config_ldap_serv_password_e': 'secret',
                                'config_ldap_user_object': '(uid=%s)',
                                'config_ldap_group_object_filter': '',
                                'config_ldap_openldap': 1
                                })
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # enable anonymous browsing
        self.fill_basic_config({'config_anonbrowse': 1})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.edit_user('Guest', {'download_role': 1})
        self.edit_user('admin', {'download_role': 0})
        # start ldap
        self.server.relisten(config=2, port=int(self.port), encrypt=None)
        self.create_user('Mümmy 7',{'email':'use1223@oxi.com','password':'1234AbC*!', 'download_role': 1})
        self.logout()
        # access opds feed
        r = requests.get('http://127.0.0.1:{}/opds'.format(self.worker_port), timeout=5)
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        # check download from guest account is possible
        r = requests.get('http://127.0.0.1:{}'.format(self.worker_port) + elements['Recently added Books']['link'], timeout=5)
        entries = self.get_opds_feed(r.text)
        r = requests.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['download'], timeout=15)
        self.assertEqual(200, r.status_code)
        self.assertEqual(len(r.content), 28590)
        self.assertEqual(r.headers['Content-Type'], 'application/pdf')
        # create cookies by logging in to admin account and try to download book again -> ToDo: cookie no longer working
        req_session = requests.session()
        login_page = req_session.get('http://127.0.0.1:{}/login'.format(self.worker_port), timeout=5)
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit': "", 'next': "/", "remember_me": "on", "csrf_token": token.group(1)}
        req_session.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload, timeout=5)
        r = req_session.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['download'], timeout=15)
        # not logged in via cookies from admin account -> guest is not allowed to download, situation unchanged
        self.assertEqual(200, r.status_code)
        # logout admin account, still no cookies
        # now login is done via basic header, means no login, guest account can download
        req_session.get('http://127.0.0.1:{}/logout'.format(self.worker_port), timeout=5)
        r = req_session.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['download'], timeout=15)
        self.assertEqual(200, r.status_code)
        # Close session, delete cookies
        req_session.close()
        # Remove download role from guest account
        self.login("admin", "admin123")
        self.edit_user('Guest', {'download_role': 0})
        time.sleep(3)
        self.logout()
        # try download from guest account, fails
        r = requests.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['download'])
        self.assertEqual(401, r.status_code)
        # create cookies by logging in to admin account and try to download book again, this will not work as cookies don't lead to log in
        req_session = requests.session()
        login_page = req_session.get('http://127.0.0.1:{}/login'.format(self.worker_port), timeout=5)
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit': "", 'next': "/", "remember_me": "on", "csrf_token": token.group(1)}
        req_session.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload, timeout=5)
        # user is not logged in via cookies, admin is not allowed to download
        r = req_session.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['download'], timeout=15)
        self.assertEqual(401, r.status_code)
        # logout admin account, still no cookies
        # now login is done via not existing basic header, means no login, guest account also not allowed to download
        req_session.get('http://127.0.0.1:{}/logout'.format(self.worker_port), timeout=5)
        r = req_session.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['download'], timeout=15)
        self.assertEqual(401, r.status_code)
        # Close session, delete cookies
        req_session.close()
        self.login("admin", "admin123")
        self.edit_user('Guest', {'download_role': 1})
        self.edit_user('admin', {'download_role': 1})
        time.sleep(3)
        self.logout()
        # try download with invalid credentials -> annoymous role is not taken, download denied
        r = requests.get('http://127.0.0.1:{}/opds/'.format(self.worker_port), auth=('admin', 'admin131'), timeout=5)
        self.assertEqual(401, r.status_code)
        # try download with invalid ldap credentials
        r = requests.get('http://127.0.0.1:{}/opds/'.format(self.worker_port), auth=('admin', 'admin123'), timeout=5)
        self.assertEqual(401, r.status_code)
        # try download with valid ldap credentials
        r = requests.get('http://127.0.0.1:{}/opds/'.format(self.worker_port), auth=('Mümmy 7', 'terces'), timeout=5)
        self.assertEqual(200, r.status_code)
        # try download with invalid ldap credentials
        r = requests.get('http://127.0.0.1:{}/opds/'.format(self.worker_port), auth=('Mümmy 7', 'secret'), timeout=5)
        self.assertEqual(401, r.status_code)


        # reset everything back to default
        self.login("admin", "admin123")
        self.fill_basic_config({'config_anonbrowse': 0})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.edit_user('admin', {'download_role': 1})
        self.edit_user('Mümmy 7', {'delete': 1})
        time.sleep(3)
        # try download from guest account, fails
        r = requests.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['download'], timeout=15)
        self.assertEqual(401, r.status_code)
        # try download with invalid credentials
        r = requests.get('http://127.0.0.1:{}/opds/'.format(self.worker_port), auth=('admin', 'admin131'), timeout=5)
        self.assertEqual(401, r.status_code)
        # try download with invalid credentials
        r = requests.get('http://127.0.0.1:{}/opds/'.format(self.worker_port), auth=('hudo', 'admin123'), timeout=5)
        self.assertEqual(401, r.status_code)

    def test_ldap_kobo_sync(self):
        self.fill_basic_config({'config_ldap_provider_url': '127.0.0.1',
                                'config_ldap_port': self.port,
                                'config_ldap_authentication': 'Simple',
                                'config_ldap_dn': 'ou=people,dc=calibreweb,dc=com',
                                'config_ldap_serv_username': 'cn=root,dc=calibreweb,dc=com',
                                'config_ldap_serv_password_e': 'secret',
                                'config_ldap_user_object': '(uid=%s)',
                                'config_ldap_group_object_filter': '',
                                'config_ldap_openldap': 1
                                })
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # start ldap
        self.server.relisten(config=2, port=int(self.port), encrypt=None)
        # create new user
        self.create_user('执一',{'email':'use10@oxi.com','password':'1234AbC*!', 'download_role': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        host = 'http://' + get_Host_IP() + ":" + self.worker_port
        self.fill_basic_config({'config_kobo_sync': 1})
        wait_for_reboot("127.0.0.1:" + self.worker_port)
        self.logout()
        self.driver.get(host)
        self.login('执一','eekretsay')
        self.goto_page('user_setup')
        self.check_element_on_page((By.ID, "config_create_kobo_token")).click()
        time.sleep(1)
        link = self.check_element_on_page((By.CLASS_NAME, "well"))
        self.kobo_adress = host + '/kobo/' + re.findall(".*/kobo/(.*)", link.text)[0]
        self.check_element_on_page((By.ID, "kobo_close")).click()
        time.sleep(2)
        self.logout()
        self.inital_sync(self.kobo_adress)

        self.login("admin", "admin123")
        time.sleep(1)
        self.edit_user('执一', {'delete': 1})
        self.fill_basic_config({'config_kobo_sync': 0})
