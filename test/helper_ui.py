# -*- coding: utf-8 -*-
try:
    import requests
except ImportError:
    pass
import time
import re
import lxml.etree
import datetime
from functools import cmp_to_key
from io import StringIO

import selenium.webdriver as webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.common.exceptions import NoSuchElementException
from selenium.common.exceptions import StaleElementReferenceException
from helper_func import wait_for_reboot


RESTRICT_TAG_ME         = 0
RESTRICT_COL_ME         = 1
RESTRICT_TAG_USER       = 2
RESTRICT_COL_USER       = 3
RESTRICT_TAG_TEMPLATE   = 4
RESTRICT_COL_TEMPLATE   = 5

# Dict for pages and the way to reach them
page = dict()
page['nav_serie'] = {'check': (By.TAG_NAME, "h1"), 'click': [(By.ID, "nav_serie")]}
page['nav_publisher'] = {'check': (By.TAG_NAME, "h1"), 'click': [(By.ID, "nav_publisher")]}
page['nav_rand'] = {'check': (By.TAG_NAME, "h2"), 'click': [(By.ID, "nav_rand")]}
page['nav_format'] = {'check': (By.TAG_NAME, "h1"), 'click': [(By.ID, "nav_format")]}
page['nav_rate'] = {'check': (By.TAG_NAME, "h1"), 'click': [(By.ID, "nav_rate")]}
page['nav_archived'] = {'check': (By.TAG_NAME, "h1"), 'click': [(By.ID, "nav_archived")]}
page['nav_new'] = {'check': None, 'click': [(By.ID, "nav_new")]}
page['nav_cat'] = {'check': (By.TAG_NAME, "h1"), 'click': [(By.ID, "nav_cat")]}
page['nav_author'] = {'check': (By.TAG_NAME, "h1"), 'click': [(By.ID, "nav_author")]}
page['nav_lang'] = {'check': (By.TAG_NAME, "h1"), 'click': [(By.ID, "nav_lang")]}
page['nav_hot'] = {'check': None, 'click': [(By.ID, "nav_hot")]}
page['nav_download'] = {'check': (By.TAG_NAME, "h1"), 'click': [(By.ID, "nav_download")]}
page['nav_list'] = {'check': (By.ID, "merge_books"), 'click': [(By.ID, "nav_list")]}
page['nav_about'] = {'check': (By.ID, "stats"), 'click': [(By.ID, "nav_about")]}
page['nav_rated'] = {'check': None, 'click': [(By.ID, "nav_rated")]}
page['nav_read'] = {'check': (By.CLASS_NAME, "read"), 'click': [(By.ID, "nav_read")]}
page['nav_unread'] = {'check': (By.CLASS_NAME, "unread"), 'click': [(By.ID, "nav_unread")]}
page['nav_archived'] = {'check': (By.CLASS_NAME, "archived"), 'click': [(By.ID, "nav_archived")]}
page['db_config'] = {'check': (By.ID, "config_calibre_dir"),
                        'click': [(By.ID, "top_admin"), (By.ID, "db_config")]}
page['thumbnail_config'] = {'check': (By.ID, "schedule_start_time"),
                        'click': [(By.ID, "top_admin"), (By.ID, "admin_edit_scheduled_tasks")]}
page['basic_config'] = {'check': (By.ID, "config_port"),
                        'click': [(By.ID, "top_admin"), (By.ID, "basic_config")]}
page['view_config'] = {'check': (By.NAME, "submit"), 'click': [(By.ID, "top_admin"), (By.ID, "view_config")]}
page['mail_server'] = {'check': (By.ID, "mail_server"), 'click': [(By.ID, "top_admin"), (By.ID, "admin_edit_email")]}
page['user_list'] = {'check': (By.ID, "user_delete_selection"), 'click': [(By.ID, "top_admin"), (By.ID, "admin_user_table")]}
page['admin_setup'] = {'check': (By.ID, "admin_edit_email"), 'click': [(By.ID, "top_admin")]}
page['user_setup'] = {'check': (By.ID, "kindle_mail"), 'click': [(By.ID, "top_user")]}
page['create_shelf'] = {'check': (By.ID, "title"), 'click': [(By.ID, "nav_createshelf")]}
page['create_user'] = {'check': (By.ID, "name"), 'click': [(By.ID, "top_admin"), (By.ID, "admin_new_user")]}
page['register'] = {'check': (By.ID, "email"), 'click': [(By.ID, "register")]}
page['tasks'] = {'check': (By.TAG_NAME, "h2"), 'click': [(By.ID, "top_tasks")]}
page['login'] = {'check': (By.NAME, "username"), 'click': [(By.ID, "logout")]}
page['unlogged_login'] = {'check': (By.NAME, "username"), 'click': [(By.ID, "login")]}
page['logviewer'] = {'check': (By.ID, "log_group"), 'click': [(By.ID, "top_admin"), (By.ID, "logfile")]}
page['adv_search'] = {'check': (By.ID, "adv_submit"), 'click': [(By.ID, "advanced_search")]}


def cust_compare(item1, item2):
    if (item1['x'] < item2['x'] and item1['y'] <= item2['y']) or (item1['y'] < item2['y'] and item1['x'] >= item2['x']):
        return -1
    else:
        # elif item1['x'] > item2['x']:
        #    return 1
        # else:
        return 0


class ui_class():

    @classmethod
    def login(cls, user, passwd):
        WebDriverWait(cls.driver, 5).until(EC.presence_of_element_located((By.ID, "username")))
        username = cls.driver.find_element(By.ID, "username")
        password = cls.driver.find_element(By.ID, "password")
        submit = cls.driver.find_element(By.NAME, "submit")
        username.send_keys(Keys.CONTROL, "a")
        username.send_keys(Keys.DELETE)
        password.send_keys(Keys.CONTROL, "a")
        password.send_keys(Keys.DELETE)
        username.send_keys(user)
        password.send_keys(passwd)
        submit.click()
        try:
            WebDriverWait(cls.driver, 5).until(EC.presence_of_element_located((By.NAME, "query")))
            return True
        except:
            return False

    @classmethod
    def logout(cls):
        logout = cls.check_element_on_page((By.ID, "logout"))
        if logout:
            logout.click()
            return cls.check_element_on_page((By.ID, "username"))
        return False

    @classmethod
    def check_user_logged_in(cls, user, noCompare=False):
        user_element = cls.check_element_on_page((By.ID, "top_user"))
        if user_element:
            if noCompare:
                return True
            if user_element.text.lower() == user.lower():
                return True
        return False

    @classmethod
    def register(cls, user, email):
        cls.goto_page('register')
        if user != '':
            username = cls.driver.find_element(By.NAME, "name")
            username.send_keys(user)
        emailfield = cls.driver.find_element(By.NAME, "email")
        submit = cls.driver.find_element(By.ID, "submit")
        emailfield.send_keys(email)
        submit.click()
        flash = cls.check_element_on_page((By.CLASS_NAME, "alert"))
        if flash:
            id = flash.get_attribute('id')
            return id
        else:
            return False

    @classmethod
    def forgot_password(cls, user):
        cls.goto_page('login')
        username = cls.driver.find_element(By.NAME, "username")
        submit = cls.driver.find_element(By.NAME, "forgot")
        username.send_keys(user)
        submit.click()
        return bool(cls.check_element_on_page((By.ID, "flash_info")))

    @classmethod
    def reset_password_via_link(cls, reset_link, new_password):
        cls.driver.get(reset_link)
        WebDriverWait(cls.driver, 5).until(EC.presence_of_element_located((By.ID, "password")))
        password = cls.driver.find_element(By.ID, "password")
        confirm_password = cls.driver.find_element(By.ID, "confirm_password")
        submit = cls.driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
        password.send_keys(new_password)
        confirm_password.send_keys(new_password)
        submit.click()
        return bool(cls.check_element_on_page((By.ID, "flash_success")))


    @classmethod
    def list_shelfs(cls, search_name=None):
        all_shelfs = cls.driver.find_elements(
            By.XPATH, "//a/i[contains(concat(' ', normalize-space(@class), ' '), ' shelf ')]/ancestor::a")
        ret_shelfs = list()
        ret_ele = None

        for shelf in all_shelfs:
            sh = dict()
            sh['id'] = shelf.get_attribute('href')[shelf.get_attribute('href').rfind('/')+1:]
            sh['name'] = " ".join(shelf.text.split(" ")[:-1])
            if sh['name'].endswith('(Public)'):
                sh['public'] = True
            else:
                sh['public'] = False
            sh['ele'] = shelf
            if search_name == sh['name']:
                if ret_ele:
                    ret_ele = [sh, ret_ele]
                else:
                    ret_ele = sh
            else:
                ret_shelfs.append(sh)
        if search_name:
            return ret_ele
        else:
            return ret_shelfs

    @classmethod
    def _robust_click(cls, target, timeout=10):
        from selenium.common.exceptions import (ElementClickInterceptedException, ElementNotInteractableException,
                                                StaleElementReferenceException)
        if not target:
            raise NoSuchElementException("Element to click not found")

        def click_when_ready(driver):
            try:
                element = driver.find_element(*target) if isinstance(target, tuple) else target
                driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});", element)
                if element.is_displayed() and element.is_enabled():
                    element.click()
                    return element
            except (ElementClickInterceptedException, ElementNotInteractableException,
                    StaleElementReferenceException, NoSuchElementException):
                return False
            return False

        return WebDriverWait(cls.driver, timeout, poll_frequency=0.25).until(
            click_when_ready, "Element {} could not be clicked".format(target))

    @classmethod
    def _wait_modal_hidden(cls, modal_id, timeout=10):
        WebDriverWait(cls.driver, timeout).until(lambda d: d.execute_script(
            "var m = document.getElementById(arguments[0]);"
            "return (!m || !m.classList.contains('show')) && !document.querySelector('.modal-backdrop');",
            modal_id), "Modal {} did not close".format(modal_id))

    @classmethod
    def click_config_accordion(cls, collapse_id, timeout=10):
        # Only open the accordion section (clicking an already opened one would collapse it again) and wait until
        # the collapse transition is finished, otherwise the contained inputs are not interactable yet
        is_open = ("var c = document.getElementById(arguments[0]);"
                   "return !!c && c.classList.contains('show') && !c.classList.contains('collapsing');")
        if not cls.driver.execute_script(is_open, collapse_id):
            selector = ".accordion-button[aria-controls='{}']".format(collapse_id)
            WebDriverWait(cls.driver, timeout).until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
            cls._robust_click((By.CSS_SELECTOR, selector), timeout=timeout)
            WebDriverWait(cls.driver, timeout).until(lambda d: d.execute_script(is_open, collapse_id))

    @classmethod
    def goto_page(cls, page_target):
        if page_target in page:
            try:
                for element in page[page_target]['click']:
                    if element == (By.ID, "nav_about"):
                        nav_about = cls.check_element_on_page((By.ID, "nav_about"), timeout=1)
                        if not nav_about or not nav_about.is_displayed():
                            profile_menu = cls.check_element_on_page((By.CSS_SELECTOR, "a.profileDrop"), timeout=1)
                            if profile_menu:
                                cls._robust_click((By.CSS_SELECTOR, "a.profileDrop"), timeout=5)
                    WebDriverWait(cls.driver, 5).until(EC.presence_of_element_located(element))
                    # goto Page
                    cls._robust_click(element, timeout=5)

                # check if got to page
                if page[page_target]['check'][0] == By.TAG_NAME:
                    WebDriverWait(cls.driver, 5).until(EC.presence_of_element_located(page[page_target]['check']))
                    if page[page_target]['check'][1] == 'h1':
                        list_type=cls.driver.find_element(By.TAG_NAME,page[page_target]['check'][1])
                    else:
                        return True
                if page[page_target]['check'][0] == By.ID:
                    WebDriverWait(cls.driver, 5).until(EC.presence_of_element_located(page[page_target]['check']))
                    return True
                elif page[page_target]['check'][0] == By.NAME:
                    WebDriverWait(cls.driver, 5).until(EC.presence_of_element_located(page[page_target]['check']))
                    return True
                elif page[page_target]['check'][0] == None:
                    return True

                if list_type:
                    return cls.driver.find_elements(By.XPATH, "//*[contains(@id, 'list_')]")
                else:
                    return False
            except:
                # page not found on current webpage
                return False
        else:
            # Page_target element not found
            return False

    @classmethod
    def change_current_user_password(cls, new_passwd):
        cls.driver.find_element(By.ID, "top_user").click()
        cls.check_element_on_page((By.ID, "password")).send_keys(new_passwd)
        cls.driver.find_element(By.ID, "user_submit").click()
        return cls.check_element_on_page((By.ID, "flash_success"))

    @classmethod
    def fill_thumbnail_config(cls, elements=None):
        cls.goto_page('thumbnail_config')
        process_options = dict()
        process_checkboxes = dict()

        checkboxes = ['schedule_generate_book_covers', 'schedule_generate_series_covers', 'schedule_reconnect',
                      "schedule_metadata_backup"]
        options = ['schedule_end_time', 'schedule_start_time']
        # check if checkboxes are in list and separate lists
        for element,key in enumerate(elements):
            if key in checkboxes:
                process_checkboxes[key] = elements[key]
            else:
                process_options[key] = elements[key]
        # process all checkboxes Todo: If status was wrong before is not included in response
        for checkbox in process_checkboxes:
            ele = cls.driver.find_element(By.ID, checkbox)
            if (elements[checkbox] == 1 and not ele.is_selected() ) or elements[checkbox] == 0 and ele.is_selected():
                ele.click()

        # process all selects
        for option, key in enumerate(process_options):
            select = Select(cls.driver.find_element(By.ID, key))
            select.select_by_visible_text(process_options[key])
        # finally submit settings
        cls.driver.find_element(By.NAME, "submit").click()

    @classmethod
    def fill_db_config(cls,elements=None):
        if not cls.check_user_logged_in('admin'):
            cls.login('admin', 'admin123')
            time.sleep(1)
        if not cls.check_element_on_page((By.ID, "config_calibre_dir")):
            cls.goto_page('db_config')
        try:
            WebDriverWait(cls.driver, 5).until(EC.presence_of_element_located((By.ID, "config_calibre_dir")))
        except Exception:
            now = datetime.datetime.now().strftime("%H:%M:%S")
            print(f"[Worker {cls.worker_id}] {now} - {cls.__name__} no config_calibre_dir visible")
        process_checkboxes = dict()
        process_elements = dict()
        process_options =dict()
        # special handling for checkboxes
        checkboxes = ['config_use_google_drive', "config_calibre_split"]
        options = ['config_google_drive_folder']

        # check if checkboxes are in list and seperate lists
        for element,key in enumerate(elements):
            if key in checkboxes:
                process_checkboxes[key] = elements[key]
            elif key in options:
                process_options[key] = elements[key]
            else:
                process_elements[key] = elements[key]
        # process all checkboxes Todo: If status was wrong before is not included in response
        for checkbox in process_checkboxes:
            ele = cls.driver.find_element(By.ID, checkbox)
            if (elements[checkbox] == 1 and not ele.is_selected() ) or elements[checkbox] == 0 and ele.is_selected():
                ele.click()

        # process all selects
        for option, key in enumerate(process_options):
            select = Select(cls.driver.find_element(By.ID, key))
            select.select_by_visible_text(process_options[key])

        # process all text fields
        for element, key in enumerate(process_elements):
            ele = cls.driver.find_element(By.ID, key)
            ele.clear()
            ele.send_keys(process_elements[key])

        # finally submit settings
        cls.driver.find_element(By.ID, "db_submit").click()

    @classmethod
    def _fill_basic_config(cls,elements=None):
        WebDriverWait(cls.driver, 5).until(EC.presence_of_element_located((By.ID, "config_port")))
        opener = list()
        process_checkboxes = dict()
        process_elements = dict()
        process_options =dict()
        # process_select = dict()
        # special handling for checkboxes
        checkboxes = ['config_uploading', 'config_anonbrowse', 'config_public_reg', 'config_remote_login',
                      'config_access_log', 'config_kobo_sync', 'config_kobo_proxy', 'config_ldap_openldap',
                      'config_use_goodreads', 'config_register_email', 'config_use_google_drive',
                      'config_allow_reverse_proxy_header_login', 'config_reverse_proxy_use_shared_secret',
                      'config_unicode_filename', 'config_password_policy', 'config_password_number',
                      'config_password_lower', 'config_password_character', 'config_password_upper',
                      'config_password_special', 'config_ratelimiter', 'config_embed_metadata']
        options = ['config_log_level', 'config_google_drive_folder', 'config_updatechannel', 'config_login_type',
                   'config_ldap_encryption', 'config_ldap_authentication', 'ldap_import_user_filter', 'config_session']
        # depending on elements open accordions or not
        if any(key in elements for key in ['config_port', 'config_certfile','config_keyfile', 'config_updatechannel']):
            opener.append("collapseone")
        if any(key in elements for key in ['config_log_level','config_logfile', 'config_access_logfile',
                                           'config_access_log']):
            opener.append("collapsetwo")
        if any(key in elements for key in ['config_uploading', 'config_anonbrowse', 'config_public_reg',
                                           'config_register_email', 'config_upload_formats',
                                           'config_remote_login', 'config_use_goodreads', 'config_goodreads_api_key',
                                           'config_goodreads_api_secret_e', 'config_kobo_sync', 'config_kobo_proxy',
                                           'config_kobo_sync_limit',
                                           'config_login_type', 'config_ldap_provider_url', 'config_ldap_port',
                                           'config_ldap_encryption', 'config_ldap_cacert_path',
                                           'config_ldap_cert_path', 'config_ldap_key_path',
                                           'config_ldap_serv_username', 'ldap_import_user_filter'
                                           'config_ldap_serv_password_e', 'config_ldap_dn', 'config_ldap_user_object',
                                           'config_ldap_group_object_filter', 'config_ldap_group_name',
                                           'config_ldap_group_members_field', 'config_ldap_openldap',
                                           'config_ldap_authentication', 'config_ldap_member_user_object',
                                           'config_1_oauth_client_id', 'config_1_oauth_client_secret',
                                           'config_2_oauth_client_id', 'config_2_oauth_client_secret',
                                           'config_allow_reverse_proxy_header_login',
                                           'config_reverse_proxy_login_header_name',
                                           'config_reverse_proxy_trusted_ips',
                                           'config_reverse_proxy_use_shared_secret',
                                           'config_reverse_proxy_login_secret_header_name',
                                           'config_reverse_proxy_login_header_secret_e',
                                           'config_unicode_filename', 'config_embed_metadata']):
            opener.append("collapsefour")
        if any(key in elements for key in ['config_calibre', 'config_kepubifypath',
                                           'config_binariesdir', 'config_rarfile_location']):
            opener.append("collapsefive")
        if any(key in elements for key in ['config_password_policy', 'config_password_number', 'config_password_lower',
                                           'config_password_upper', 'config_password_special', 'config_session',
                                           'config_password_min_length', 'config_password_character',
                                           'config_ratelimiter', 'config_limiter_uri', 'config_limiter_options']):
            opener.append("collapsesix")

        # open all necessary accordions
        for o in opener:
            cls.click_config_accordion(o)
        # check if checkboxes are in list and seperate lists
        for element,key in enumerate(elements):
            if key in checkboxes:
                process_checkboxes[key] = elements[key]
            elif key in options:
                process_options[key] = elements[key]
            # elif key in selects:
            #     process_select[key] = elements[key]
            else:
                process_elements[key] = elements[key]
        # process all checkboxes Todo: If status was wrong before is not included in response
        for checkbox in process_checkboxes:
            ele = cls.driver.find_element(By.ID, checkbox)
            if (elements[checkbox] == 1 and not ele.is_selected() ) or elements[checkbox] == 0 and ele.is_selected():
                cls._robust_click(ele)
                WebDriverWait(cls.driver, 5).until(
                    lambda d: ele.is_selected() == bool(elements[checkbox]),
                    "Checkbox {} not toggled".format(checkbox))

        # process all selects
        for option, key in enumerate(process_options):
            select = Select(cls.driver.find_element(By.ID, key))
            select.select_by_visible_text(process_options[key])

        # process all text fields
        for element, key in enumerate(process_elements):
            ele = cls.driver.find_element(By.ID, key)
            ele.clear()
            ele.send_keys(process_elements[key])

        # finally submit settings
        cls.driver.find_element(By.NAME, "submit").click()


    @classmethod
    def fill_basic_config(cls, elements=None, reboot_address=None):
        if not cls.check_user_logged_in('admin'):
            cls.login('admin', 'admin123')
            time.sleep(1)
        if not cls.goto_page('basic_config'):
            # On long-running suites the session can already be back on the login page.
            if cls.check_element_on_page((By.ID, "username")):
                cls.login('admin', 'admin123')
                time.sleep(1)
            if not cls.goto_page('basic_config'):
                wait_for_reboot(reboot_address or f"http://127.0.0.1:{cls.worker_port}")
                if not cls.goto_page('basic_config'):
                    now = datetime.datetime.now().strftime("%H:%M:%S")
                    print(f"[Worker {cls.worker_id}] {now} - {cls.__name__} basic_config page not reached")
                    print("page not reached")
                    return False
        if not cls.check_element_on_page((By.ID, "config_port"), timeout=10):
            now = datetime.datetime.now().strftime("%H:%M:%S")
            print(f"[Worker {cls.worker_id}] {now} - {cls.__name__} config_port not visible")
            return False
        cls._fill_basic_config(elements)

    @classmethod
    def fill_view_config(cls,elements=None):
        cls.goto_page('view_config')
        WebDriverWait(cls.driver, 5).until(EC.presence_of_element_located((By.CLASS_NAME, "discover")))
        opener = list()
        process_checkboxes = dict()
        process_elements = dict()
        # process_options = dict()
        process_selects = dict()
        # special handling for checkboxes
        checkboxes = ['admin_role', 'download_role', 'upload_role', 'edit_role', 'delete_role', 'passwd_role',
                      'viewer_role', 'edit_shelf_role', 'show_32', 'show_16', 'show_128', 'show_32768',
                        'show_2', 'show_4', 'show_8', 'show_64', 'show_256', 'show_8192', 'show_16384',
                        'Show_detail_random', 'show_4096', 'show_65536', 'show_131072']
        selects = ['config_theme', 'config_restricted_column', 'config_read_column']
        # depending on elements open accordions or not
        if any(key in elements for key in ['config_calibre_web_title', 'config_books_per_page', 'config_theme',
                                           'config_random_books', 'config_columns_to_ignore', 'config_authors_max',
                                           'config_restricted_column', 'config_read_column', 'config_title_regex']):
            opener.append("collapsefour")
        if any(key in elements for key in ['admin_role', 'download_role', 'upload_role', 'edit_role', 'viewer_role',
                                           'delete_role', 'passwd_role', 'edit_shelf_role']):
            opener.append("collapsesix")
        if any(key in elements for key in ['show_32', 'show_16', 'show_128', 'show_32768', 'show_65536',
                                           'show_2', 'show_4', 'show_8', 'show_64', 'show_8192', 'show_16384',
                                           'show_256', 'Show_detail_random', 'show_4096', 'show_131072']):
            opener.append("collapseseven")

        # open all necessary accordions
        for o in opener:
            cls.click_config_accordion(o)
        # check if checkboxes are in list and seperate lists
        for element,key in enumerate(elements):
            if key in checkboxes:
                process_checkboxes[key] = elements[key]
            #elif key in options:
            #    process_options[key] = elements[key]
            elif key in selects:
                process_selects[key] = elements[key]
            else:
                process_elements[key] = elements[key]

        # process all checkboxes Todo: If status was wrong before is not included in response
        for checkbox in process_checkboxes:
            ele = cls.driver.find_element(By.ID, checkbox)
            if (elements[checkbox] == 1 and not ele.is_selected() )or elements[checkbox] == 0 and ele.is_selected():
                ele.click()

        # process all text fields
        for element, key in enumerate(process_elements):
            ele = cls.driver.find_element(By.ID, key)
            ele.clear()
            ele.send_keys(process_elements[key])

        for option, key in enumerate(process_selects):
            select = Select(cls.driver.find_element(By.ID, key))
            select.select_by_visible_text(process_selects[key])

        # finally submit settings
        cls.driver.find_element(By.NAME, "submit").click()

    @classmethod
    def restart_calibre_web(cls, host="127.0.0.1:"):
        address = host + cls.worker_port
        if not address.startswith("http"):
            address = "http://" + address
        if not cls.check_element_on_page((By.ID, 'admin_restart'), timeout=1):
            cls.goto_page('admin_setup')
        WebDriverWait(cls.driver, 10).until(EC.presence_of_element_located((By.ID, 'admin_restart')))
        cls._robust_click((By.ID, 'admin_restart'))
        WebDriverWait(cls.driver, 10).until(EC.visibility_of_element_located((By.ID, "restart")))
        cls._robust_click((By.ID, "restart"))
        # wait until the old instance is gone, otherwise the "reboot" would be detected on the old instance
        end = time.time() + 15
        while time.time() < end:
            try:
                requests.get(address, timeout=1)
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
                break
            time.sleep(0.3)
        else:
            raise TimeoutException("Calibre-Web did not stop before restarting")
        wait_for_reboot(address)
        # make sure the new instance really answers requests before continuing
        end = time.time() + 30
        while time.time() < end:
            try:
                if requests.get(address + "/login", timeout=3).status_code < 500:
                    break
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
                pass
            time.sleep(0.5)
        else:
            raise TimeoutException("Calibre-Web did not respond after restarting")

    def reconnect_database(self):
        self.goto_page('admin_setup')
        self.driver.find_element(By.ID, 'restart_database').click()
        time.sleep(1)
        element = self.check_element_on_page((By.ID, "DialogFinished"))
        element.click()
        time.sleep(3)

    @classmethod
    def stop_calibre_web(cls, proc=None, port= None):
        if port is None:
            port = cls.worker_port
        try:
            cls.goto_page('admin_setup')
        except:
            cls.driver.get("http://127.0.0.1:" + port)
            if not cls.check_user_logged_in("admin", True):
                cls.login('admin','admin123')
            cls.goto_page('admin_setup')
        try:
            cls.driver.find_element(By.ID, 'admin_stop').click()
            element = cls.check_element_on_page((By.ID, "shutdown"))
            element.click()
        except:
            pass
        try:
            if cls.p:
                time.sleep(3)
                cls.p.poll()
        except:
            pass
        if proc:
            try:
                proc.terminate()
            except:
                pass
            time.sleep(3)
            proc.poll()
            proc.stdout.close()
            proc.stderr.close()


    def list_domains(self, allow=True):
        if not self.check_element_on_page((By.ID, "mail_server")):
            if not self.goto_page('mail_server'):
                print('got page failed')
                return False
        if allow:
            table_id = 'domain-allow-table'
        else:
            table_id = 'domain-deny-table'
        if not self.check_element_on_page((By.ID, table_id)):
            print('table not found')
            return False
        time.sleep(1)
        parser = lxml.etree.HTMLParser()
        html = self.driver.page_source

        tree = lxml.etree.parse(StringIO(html), parser)
        vals = tree.xpath("//table[@id='" + table_id + "']/tbody/tr")
        val = list()
        for va in vals:
            try:
                go = va.getchildren()[0].getchildren()[0]
                id = go.attrib['data-pk']
                table = self.driver.find_element(By.ID, table_id)
                editButton = table.find_element(By.CSS_SELECTOR, "a[data-pk='"+id+"']")
                delButton = table.find_element(By.CSS_SELECTOR, "a[data-value='"+id+"']")
                val.append({'domain':go.text, 'delete': delButton, 'edit':editButton, 'id': id})
            except IndexError:
                pass
        return val

    def edit_domains(self, id,  new_value, accept, allow=True):
        if allow:
            table_id = 'domain-allow-table'
        else:
            table_id = 'domain-deny-table'
        if not self.check_element_on_page((By.ID, table_id)):
            return False
        table = self.driver.find_element(By.ID, table_id)
        editButton = table.find_element(By.CSS_SELECTOR, "a[data-pk='" + str(id) + "']")
        if not editButton:
            return False
        editButton.click()
        editor = WebDriverWait(self.driver, 10).until(
            lambda driver: next((element for element in table.find_elements(
                By.CSS_SELECTOR, ".editable-container input")
                if element.is_displayed() and element.is_enabled()), False))
        editor.clear()
        editor.send_keys(new_value)
        form = editor.find_element(By.XPATH, "ancestor::form")
        submit = form.find_element(By.CLASS_NAME, "editable-submit" if accept else "editable-cancel")
        submit.click()
        WebDriverWait(self.driver, 10).until(EC.invisibility_of_element(editor))

    def delete_domains(self, id, accept, allow=True):
        if allow:
            table_id = 'domain-allow-table'
        else:
            table_id = 'domain-deny-table'
        if not self.check_element_on_page((By.ID, table_id)):
            return False
        deleteButton = self.check_element_on_page((By.CSS_SELECTOR, "a[data-value='" + id + "']"))
        if not deleteButton:
            return False
        deleteButton.click()
        time.sleep(1)
        if accept:
            submit = self.check_element_on_page((By.ID, "btnConfirmYes-GeneralDeleteModal"))
        else:
            submit = self.check_element_on_page((By.ID, "btnConfirmNo-GeneralDeleteModal"))
        submit.click()
        time.sleep(2)

    def add_domains(self, new_value, allow=True):
        if allow:
            edit = self.check_element_on_page((By.ID, "domainname_allow"))
            add = self.check_element_on_page((By.ID, "domain_allow_submit"))
        else:
            edit = self.check_element_on_page((By.ID, "domainname_deny"))
            add = self.check_element_on_page((By.ID, "domain_deny_submit"))
        if not edit:
            return False
        edit.clear()
        edit.send_keys(new_value)
        if not add:
            return False
        add.click()

    def list_restrictions(self, type, username=""):
        modal = self.check_element_on_page((By.ID, "restrictModal"), timeout=1)
        if modal and modal.is_displayed():
            close = self.check_element_on_page((By.ID, "restrict_close"))
            if close:
                close.click()
                WebDriverWait(self.driver, 5).until(EC.invisibility_of_element(modal))
                WebDriverWait(self.driver, 5).until(
                    EC.invisibility_of_element_located((By.CLASS_NAME, "modal-backdrop")))

        if type == RESTRICT_TAG_ME:
            if not self.goto_page('user_setup'):
                return False
            restrict = self.check_element_on_page((By.ID, 'get_user_tags'))
            if not restrict:
                return False
            restrict.click()
        elif type == RESTRICT_COL_ME:
            if not self.goto_page('user_setup'):
                return False
            restrict = self.check_element_on_page((By.ID, 'get_user_column_values'))
            if not restrict:
                return False
            restrict.click()
        elif type == RESTRICT_TAG_USER:
            if username:
                self.goto_page('admin_setup')
                user = self.driver.find_elements(By.XPATH, "//table[@id='table_user']/tbody/tr/td/a")
                for ele in user:
                    if username == ele.text:
                        ele.click()
                        if not self.check_element_on_page((By.ID, "email")):
                            print('Could not edit user: %s' % username)
                            return False
                        break
            restrict = self.check_element_on_page((By.ID, 'get_user_tags'))
            if not restrict:
                return False
            restrict.click()
        elif type == RESTRICT_COL_USER:
            if username:
                self.goto_page('admin_setup')
                user = self.driver.find_elements(By.XPATH, "//table[@id='table_user']/tbody/tr/td/a")
                for ele in user:
                    if username == ele.text:
                        ele.click()
                        if not self.check_element_on_page((By.ID, "email")):
                            print('Could not edit user: %s' % username)
                            return False
                        break
            restrict = self.check_element_on_page((By.ID, 'get_user_column_values'))
            if not restrict:
                return False
            restrict.click()
        elif type == RESTRICT_TAG_TEMPLATE:
            self.goto_page('view_config')
            WebDriverWait(self.driver, 5).until(EC.presence_of_element_located((By.CLASS_NAME, "discover")))
            self.click_config_accordion("collapseseven")
            restrict = self.check_element_on_page((By.ID, 'get_tags'))
            if not restrict:
                return False
            restrict.click()
        elif type == RESTRICT_COL_TEMPLATE:
            self.goto_page('view_config')
            WebDriverWait(self.driver, 5).until(EC.presence_of_element_located((By.CLASS_NAME, "discover")))
            self.click_config_accordion("collapseseven")
            restrict = self.check_element_on_page((By.ID, 'get_column_values'))
            if not restrict:
                return False
            restrict.click()
        else:
            print('unknown restriction type')
            return False
        table_id='restrict-elements-table'
        if not self.check_element_on_page((By.ID, table_id)):
            return False
        rows = self.driver.execute_script(
            "return $('#restrict-elements-table').bootstrapTable('getData') || [];")
        val = list()
        for row in rows:
            id = row.get('id', '')
            if not id:
                continue
            restriction = row.get('Element', '')
            restriction_type = row.get('type', '')
            delButton = self.check_element_on_page((By.CSS_SELECTOR, "div[data-restriction-id='" + id + "']"))
            val.append({'restriction': restriction,
                        'delete': delButton,
                        'edit': None,
                        'id': id,
                        'type': restriction_type})
        return val

    def edit_restrictions(self, id,  new_value, accept):
        table_id = 'restrict-elements-table'
        if not self.check_element_on_page((By.ID, table_id)):
            return False
        editButton = self.check_element_on_page((By.CSS_SELECTOR, "a[data-pk='" + id + "']"))
        if not editButton:
            return False
        editButton.click()
        editor=self.check_element_on_page((By.CLASS_NAME, "input-sm"))
        if not editor:
            return False
        editor.clear()
        editor.send_keys(new_value)
        if accept:
            submit = self.check_element_on_page((By.CLASS_NAME, "editable-submit"))
        else:
            submit = self.check_element_on_page((By.CLASS_NAME, "editable-cancel"))
        submit.click()

    def delete_restrictions(self, id):
        table_id = 'restrict-elements-table'
        if not self.check_element_on_page((By.ID, table_id)):
            return False
        deleteButton = self.check_element_on_page((By.CSS_SELECTOR, "div[data-restriction-id='" + id + "']"))
        time.sleep(1)
        if not deleteButton:
            return False
        deleteButton.click()

    def add_restrictions(self, new_value, allow=True):
        edit = self.check_element_on_page((By.ID, "add_element"))
        time.sleep(1)
        if allow:
            add = self.check_element_on_page((By.ID, "submit_allow"))
        else:
            add = self.check_element_on_page((By.ID, "submit_restrict"))
        if not edit:
            return False
        if isinstance(new_value, str):
            values = [new_value]
        else:
            values = new_value
        self.driver.execute_script("if(arguments[0].tomselect){arguments[0].tomselect.clear();}", edit)
        self.select_tom_select_options(self.check_element_on_page((By.ID, "add_restriction")), values)
        if not add:
            return False
        add.click()

    @classmethod
    def setup_server(cls, test_on_return, elements):
        cls.goto_page('mail_server')
        process_options = dict()
        process_elements = dict()
        options = ['mail_use_ssl']
        for element,key in enumerate(elements):
            if key in options:
                process_options[key] = elements[key]
            else:
                process_elements[key] = elements[key]

        # process all selects
        for option, key in enumerate(process_options):
            select = Select(cls.driver.find_element(By.ID, key))
            select.select_by_visible_text(process_options[key])

        # process all text fields
        for element, key in enumerate(process_elements):
            ele = cls.driver.find_element(By.ID, key)
            ele.clear()
            ele.send_keys(process_elements[key])
        if test_on_return:
            clicker = 'test'
        else:
            clicker = 'submit'
        cls.driver.find_element(By.NAME, clicker).click()

    @classmethod
    def check_element_on_page(cls, element, no_element=None, timeout=5):
        try:
            if no_element:
                WebDriverWait(cls.driver, timeout).until(EC.presence_of_element_located(no_element))
                timeout = 0
            el = WebDriverWait(cls.driver, timeout).until(EC.presence_of_element_located(element))
            return el
        except TimeoutException:
            return False

    @classmethod
    def edit_user(cls, name, element, abort=False):
        if cls.navigate_to_user(name):
            return cls.change_user(element, abort)
        return False

    @classmethod
    def navigate_to_user(cls, name):
        cls.goto_page('admin_setup')
        user = cls.driver.find_elements(By.XPATH, "//table[@id='table_user']/tbody/tr/td/a")
        # table
        if not user:
            user_table = cls.check_element_on_page((By.ID, "admin_user_table"))
            if not user_table:
                return False
            else:
                user_table.click()
                # wait for page loaded
                cls.check_element_on_page((By.ID, "user_delete_selection"))
                time.sleep(1)
                search = cls.check_element_on_page((By.CLASS_NAME, "search-input"))
                if search:
                    search.send_keys(name)
                    cls.check_element_on_page((By.NAME, "search")).click()
                    time.sleep(1)
                users = cls.driver.find_elements(By.XPATH, "//table[@id='user-table']/tbody/tr")
                for usr in users:
                    if len(usr.find_elements(By.XPATH, "//td/a[@data-name='name'][text()='" + name + "']")):
                        usr.find_element(By.XPATH, "//td/a").click()
                        if not cls.check_element_on_page((By.ID, "email")):
                            print('Could not edit user: %s' % name)
                            return False
                        return True
        else:
            for ele in user:
                if name == ele.text:
                    ele.click()
                    if not cls.check_element_on_page((By.ID, "email")):
                        print('Could not edit user: %s' % name)
                        return False
                    return True
        print('User: %s not found' % name)
        return False

    def get_user_settings(self, name):
        if self.navigate_to_user(name):
            user_settings=dict()
            element = self.check_element_on_page((By.ID, "name"), (By.CLASS_NAME, "discover"))
            if element:
                user_settings['name'] = element.get_attribute('value')
            else:
                user_settings['name'] = None
            user_settings['email'] = self.check_element_on_page((By.ID, "email")).get_attribute('value')
            user_settings['kindle_mail'] = self.check_element_on_page((By.ID, "kindle_mail")).get_attribute('value')
            element = self.check_element_on_page((By.ID, "locale"), (By.CLASS_NAME, "discover"))
            if element:
                user_settings['locale'] = element.get_attribute('value')
            else:
                user_settings['locale'] = None
            # user_settings['locale'] = Select(self.check_element_on_page((By.ID, "locale"))).first_selected_option.text
            user_settings['default_language'] = Select(self.check_element_on_page((By.ID, "default_language"))).first_selected_option.text
            user_settings['show_2'] = int(self.check_element_on_page((By.ID, "show_2")).is_selected())
            user_settings['show_4'] = int(self.check_element_on_page((By.ID, "show_4")).is_selected())
            user_settings['show_8'] = int(self.check_element_on_page((By.ID, "show_8")).is_selected())
            user_settings['show_16'] = int(self.check_element_on_page((By.ID, "show_16")).is_selected())
            user_settings['show_32'] = int(self.check_element_on_page((By.ID, "show_32")).is_selected())
            user_settings['show_64'] = int(self.check_element_on_page((By.ID, "show_64")).is_selected())
            user_settings['show_128'] = int(self.check_element_on_page((By.ID, "show_128")).is_selected())
            element = self.check_element_on_page((By.ID, "show_256"), (By.CLASS_NAME, "discover"))
            if element:
                user_settings['show_256'] = element.is_selected()
            else:
                user_settings['show_256'] = None
            user_settings['show_512'] = None
            user_settings['show_1024'] = None  # was sorted
            user_settings['show_2048'] = None  # was mature content
            user_settings['show_4096'] = int(self.check_element_on_page((By.ID, "show_4096")).is_selected())
            user_settings['show_8192'] = int(self.check_element_on_page((By.ID, "show_8192")).is_selected())
            user_settings['show_16384'] = int(self.check_element_on_page((By.ID, "show_16384")).is_selected())
            element = self.check_element_on_page((By.ID, "show_32768"), (By.CLASS_NAME, "discover"))
            if element:
                user_settings['show_32768'] = element.is_selected()
            else:
                user_settings['show_32768'] = None
            element = self.check_element_on_page((By.ID, "show_65536"), (By.CLASS_NAME, "discover"))
            if element:
                user_settings['show_65536'] = element.is_selected()
            else:
                user_settings['show_65536'] = None
            element = self.check_element_on_page((By.ID, "show_131072"), (By.CLASS_NAME, "discover"))
            if element:
                user_settings['show_131072'] = element.is_selected()
            else:
                user_settings['show_131072'] = None
            user_settings['Show_detail_random'] = int(self.check_element_on_page((By.ID, "Show_detail_random")).is_selected())
            element = self.check_element_on_page((By.ID, "admin_role"), (By.CLASS_NAME, "discover"))
            if element:
                user_settings['admin_role'] = element.is_selected()
            else:
                user_settings['admin_role'] = None

            user_settings['download_role'] = int(self.check_element_on_page((By.ID, "download_role")).is_selected())
            element = self.check_element_on_page((By.ID, "upload_role"), (By.CLASS_NAME, "discover"))
            if element:
                user_settings['upload_role'] = element.is_selected()
            else:
                user_settings['upload_role'] = None
            element = self.check_element_on_page((By.ID, "edit_role"), (By.CLASS_NAME, "discover"))
            if element:
                user_settings['edit_role'] = element.is_selected()
            else:
                user_settings['edit_role'] = None
            element = self.check_element_on_page((By.ID, "delete_role"), (By.CLASS_NAME, "discover"))
            if element:
                user_settings['delete_role'] = element.is_selected()
            else:
                user_settings['delete_role'] = None
            element = self.check_element_on_page((By.ID, "kobo_only_shelves_sync"), (By.CLASS_NAME, "discover"))
            if element:
                user_settings['kobo_only_shelves_sync'] = element.is_selected()
            else:
                user_settings['kobo_only_shelves_sync'] = None
            element = self.check_element_on_page((By.ID, "passwd_role"), (By.CLASS_NAME, "discover"))
            if element:
                user_settings['passwd_role'] = element.is_selected()
            else:
                user_settings['passwd_role'] = None
            element = self.check_element_on_page((By.ID, "edit_shelf_role"), (By.CLASS_NAME, "discover"))
            if element:
                user_settings['edit_shelf_role'] = element.is_selected()
            else:
                user_settings['edit_shelf_role'] = None
            user_settings['viewer_role'] = int(self.check_element_on_page((By.ID, "viewer_role")).is_selected())
            return user_settings
        return False

    @classmethod
    def change_visibility_me(cls, nav_element):
        ''' All Checkboses are:
            'show_32','show_512', 'show_16', 'show_128', 'show_2', 'show_4',
            'show_8', 'show_64', 'show_256', 'Show_detail_random' '''
        selects = ['locale', 'default_language']
        cls.goto_page('user_setup')
        process_selects = dict()
        process_checkboxes = dict()
        if 'kindle_mail' in nav_element:
            ele = cls.driver.find_element(By.ID, 'kindle_mail')
            ele.clear()
            ele.send_keys(nav_element['kindle_mail'])
            nav_element.pop('kindle_mail')
        if 'password' in nav_element:
            ele = cls.driver.find_element(By.ID, 'password')
            ele.clear()
            ele.send_keys(nav_element['password'])
            nav_element.pop('password')
        if 'email' in nav_element:
            ele = cls.driver.find_element(By.ID, 'email')
            ele.clear()
            ele.send_keys(nav_element['email'])
            nav_element.pop('email')


        # check if checkboxes are in list and seperate lists
        for element,key in enumerate(nav_element):
            if key in selects:
                process_selects[key] = nav_element[key]
            else:
                process_checkboxes[key] = nav_element[key]

        # process all checkboxes Todo: If status was wrong before is not included in response
        for checkbox in process_checkboxes:
            ele = cls.driver.find_element(By.ID, checkbox)
            if (nav_element[checkbox] == 1 and not ele.is_selected()) or nav_element[checkbox] == 0 and ele.is_selected():
                ele.click()

        # process all selects
        for option, key in enumerate(process_selects):
            select = Select(cls.driver.find_element(By.ID, key))
            select.select_by_visible_text(process_selects[key])

        # finally submit settings
        cls.driver.find_element(By.ID, "user_submit").click()

    def click_shelf_action(self, locator):
        action = self.check_element_on_page(locator)
        action.click()
        WebDriverWait(self.driver, 10).until(EC.staleness_of(action))

    def create_shelf(self, name, public=False, sync=None):
        self.goto_page('create_shelf')
        ele = self.check_element_on_page((By.ID,'title'))
        if ele:
            ele.clear()
            ele.send_keys(name)
            if public:
                public_shelf = self.check_element_on_page((By.NAME,'is_public'))
                if public_shelf:
                    public_shelf.click()
                else:
                    return False
            if sync:
                sync_shelf = self.check_element_on_page((By.NAME, 'kobo_sync'))
                if sync_shelf:
                    sync_shelf.click()
            submit = self.check_element_on_page((By.ID, 'submit'))
            if submit:
                submit.click()
                return True
        return False

    def change_shelf(self, name, new_name=None, public=None, sync=None):
        shelf = self.list_shelfs(name)
        if shelf:
            shelf['ele'].click()
            edit = self.check_element_on_page((By.ID, "edit_shelf"))
            self.assertTrue(edit)
            edit.click()
            if new_name:
                title = self.check_element_on_page((By.ID, "title"))
                self.assertTrue(title)
                title.clear()
                title.send_keys(new_name)
            if public != None:
                access = self.check_element_on_page((By.NAME, "is_public"))
                self.assertTrue(access)
                if (public == 1 and not access.is_selected()) or public == 0 and access.is_selected():
                    access.click()
            if sync != None:
                sync_box = self.check_element_on_page((By.NAME, "kobo_sync"))
                self.assertTrue(sync_box)
                if (sync == 1 and not sync_box.is_selected()) or sync == 0 and sync_box.is_selected():
                    sync_box.click()

            if new_name or public or sync:
                submit = self.check_element_on_page((By.ID, "submit"))
                submit.click()
                self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        else:
            return False
        ele = self.check_element_on_page((By.ID,'title'))
        if ele:
            ele.clear()
            ele.send_keys(name)
            if public:
                public_shelf = self.check_element_on_page((By.NAME,'is_public'))
                if public_shelf:
                    public_shelf.click()
                else:
                    return False
            submit = self.check_element_on_page((By.ID, 'user_submit'))
            if submit:
                submit.click()
                return True
        return False

    def delete_shelf(self, name=None):
        if name:
            self.list_shelfs(name)['ele'].click()
        self.check_element_on_page((By.ID, "delete_shelf")).click()
        time.sleep(1)
        self.check_element_on_page((By.ID, "btnConfirmYes-GeneralDeleteModal")).click()
        time.sleep(1)
        return


    @classmethod
    def create_user(cls, name, config):
        if name:
            config['name'] = name
        cls.goto_page('create_user')
        return cls.change_user(config)

    @classmethod
    def get_user_list(cls):
        cls.goto_page('admin_setup')
        userlist = cls.driver.find_elements(By.XPATH, "//table[@id='table_user']/tbody/tr/td[1]")
        users = list()
        for element in userlist:
            users.append(element.text)
        return users

    @classmethod
    def change_user(cls, config, abort=False):
        ''' All Checkboses are:
            'show_32','show_512', 'show_16', 'show_128', 'show_2', 'show_4',
            'show_8', 'show_64', 'show_256', 'Show_detail_random' '''
        selects = ['locale', 'default_language']
        text_inputs = ['kindle_mail', 'email', 'password', 'name']
        process_selects = dict()
        process_checkboxes = dict()
        process_text = dict()
        if 'delete' in config:
            if config['delete'] == 1:
                time.sleep(2)
                cls.driver.find_element(By.ID, 'btndeluser').click()
                time.sleep(2)
                if not abort:
                    cls.driver.find_element(By.ID, 'btnConfirmYes-GeneralDeleteModal').click()
                else:
                    cls.driver.find_element(By.ID, 'btnConfirmNo-GeneralDeleteModal').click()
                time.sleep(2)
                if abort:
                    cls.check_element_on_page((By.ID, "back")).click()
                    time.sleep(1)
                return

        # check if checkboxes are in list and seperate lists
        if 'resend_password' in config:
            ele = cls.driver.find_element(By.ID, 'resend_password')
            if ele:
                ele.click()
                return cls.driver.find_element(By.ID, 'flash_success')
            return ele

        for element,key in enumerate(config):
            if key in selects:
                process_selects[key] = config[key]
            elif key in text_inputs:
                process_text[key] = config[key]
            else:
                process_checkboxes[key] = config[key]

        # process all checkboxes Todo: If status was wrong before is not included in response
        for checkbox in process_checkboxes:
            ele = cls.driver.find_element(By.ID, checkbox)
            if (config[checkbox] == 1 and not ele.is_selected()) or config[checkbox] == 0 and ele.is_selected():
                ele.click()
                eleclick = cls.driver.find_element(By.ID, checkbox)
                if (config[checkbox] == 1 and not eleclick.is_selected()) or config[checkbox] == 0 and eleclick.is_selected():
                    print('click did not work')
                    time.sleep(2)
                    ele.click()

        # process all selects
        for option, key in enumerate(process_selects):
            select = Select(cls.driver.find_element(By.ID, key))
            select.select_by_visible_text(process_selects[key])

        # process all text fields
        for element, key in enumerate(process_text):
            ele = cls.driver.find_element(By.ID, key)
            ele.clear()
            ele.send_keys(config[key])

        # finally submit settings
        cls.driver.find_element(By.ID, "user_submit").click()


    @classmethod
    def get_opds_index(cls,text):
        ret = dict()
        parser = lxml.etree.HTMLParser()
        try:
            tree = lxml.etree.fromstring(text.encode('utf-8'), parser)
            ret['updated'] = tree.xpath("/html/body/feed/updated")[0].text
            ret['favicon'] = tree.xpath("/html/body/feed/icon")[0].text
            links= tree.xpath("/html/body/feed/link")
            ret['links'] = links
            for link in links:
                if link.attrib['rel'] == "self":
                    ret['self_link'] = link.attrib['href']
                if link.attrib['rel'] == "start":
                    ret['start_link'] = link.attrib['href']
                if link.attrib['rel'] == "search" and link.attrib['type'] == "application/opensearchdescription+xml":
                    ret['osd_link'] = link.attrib['href']
                if link.attrib['rel'] == "search" and link.attrib['type'] == "application/atom+xml":
                    ret['search_link'] = link.attrib['href']
            ret['title'] = tree.xpath("/html/body/feed/title")[0].text
            ret['id'] = tree.xpath("/html/body/feed/id")[0].text
            ret['update'] = tree.xpath("/html/body/feed/updated")[0].text
            ret['author'] = tree.xpath("/html/body/feed/author/name")[0].text
            ret['uri'] = tree.xpath("/html/body/feed/author/uri")[0].text
            for element in tree.xpath("/html/body/feed/entry"):
                el = dict()
                el['link'] = element.find('link').attrib['href']
                el['id'] = element.find('id').text
                el['updated'] = element.find('updated').text
                el['content'] = element.find('content').text
                ret[element.find('title').text] = el
        except:
            pass
        return ret


    @classmethod
    def get_opds_feed(cls, text):
        ret = dict()
        parser = lxml.etree.HTMLParser()
        try:
            tree = lxml.etree.fromstring(text.encode('utf-8'), parser)
            # tree = lxml.etree.parse(StringIO(text.encode('utf-8')), parser)
            ret['title'] = tree.xpath("/html/body/feed/title")[0].text
            ret['id'] = tree.xpath("/html/body/feed/id")[0].text
            ret['favicon'] = tree.xpath("/html/body/feed/icon")[0].text
            links= tree.xpath("/html/body/feed/link")
            ret['links'] = links
            for link in links:
                if link.attrib['rel'] == "self":
                    ret['self_link'] = link.attrib['href']
                if link.attrib['rel'] == "start":
                    ret['start_link'] = link.attrib['href']
                if link.attrib['rel'] == "up":
                    ret['up_link'] = link.attrib['href']
                if link.attrib['rel'] == "first":
                    ret['first_link'] = link.attrib['href']
                if link.attrib['rel'] == "next":
                    ret['next_link'] = link.attrib['href']
                if link.attrib['rel'] == "previous":
                    ret['previous_link'] = link.attrib['href']
                if link.attrib['rel'] == "search" and link.attrib['type'] == "application/opensearchdescription+xml":
                    ret['osd_link'] = link.attrib['href']
                if link.attrib['rel'] == "search" and link.attrib['type'] == "application/atom+xml":
                    ret['search_link'] = link.attrib['href']
            ret['update'] = tree.xpath("/html/body/feed/updated")[0].text
            ret['author'] = tree.xpath("/html/body/feed/author/name")[0].text
            ret['uri'] = tree.xpath("/html/body/feed/author/uri")[0].text
            ret['elements'] = list()
            key = 0
            for element in tree.xpath("/html/body/feed/entry"):
                el = dict()
                e = element.find('link')
                if e.get('rel', "") in ["http://opds-spec.org/image", "subsection"]:
                    el['link'] = e.attrib['href']
                else:
                    el['link'] = ""
                el['id'] = element.find('id').text
                el['title'] = element.find('title').text
                ele =  element.find('language')
                if ele is not None and ele.text:
                    el['language'] = ele
                ele = element.findall('link')
                if ele is not None:
                    el['cover'] = ele[0].attrib['href']
                    if len(ele) >=2:
                        el['download'] = ele[2].attrib['href']
                        el['filesize'] = ele[2].attrib['length']
                        el['filetype'] = ele[2].attrib['type']
                        el['time'] = ele[2].attrib['mtime']
                ele = element.findall('author')
                if ele != []:
                    author_list = list()
                    for e in ele:
                        for aut in e.getchildren():
                            author_list.append(aut.text)
                    el['author']= author_list
                    el['author_len'] = len(el['author'])
                ele = element.find('summary')
                if ele is not None:
                    el['comment'] = ele
                ele = element.find('category')
                if ele is not None:
                    tag_list = list()
                    for tag in ele:
                        tag_list.append(tag.attrib['term'])
                    el['tags'] = tag_list
                    el['tag_len'] = len(el['tags'])
                ele = element.find('content')
                if ele is not None:
                    vals = '\n'.join([n.strip() for n in ele.itertext()]).strip().split("\n")
                    results = dict()
                    for v in vals:
                        key_pair = v.split(":")
                        # Not 100% perfect, the comment isn't correctly parsed if a : is in it (maybe parse for capital letters)
                        if len(key_pair) > 1:
                            results[key_pair[0].strip()] = key_pair[1].strip()
                            continue
                        if len(key_pair[0]) > 2:
                            if "COMMENT" in results:
                                results["COMMENT"] +=key_pair[0]
                            else:
                                results["COMMENT"] = key_pair[0]
                    el['content'] = results
                ret['elements'].append(el)
                key += 1
        except:
            pass
        ret['len'] = key
        return ret


    @classmethod
    def get_opds_search(cls, text):
        ret = dict()
        parser = lxml.etree.HTMLParser()
        try:
            tree = lxml.etree.fromstring(text.encode('utf-8'), parser)
            ret['longname'] = tree.xpath("/html/body/opensearchdescription/longname")[0].text
            ret['shortname'] = tree.xpath("/html/body/opensearchdescription/shortname")[0].text
            ret['description'] = tree.xpath("/html/body/opensearchdescription/description")[0].text
            ret['author'] = tree.xpath("/html/body/opensearchdescription/developer")[0].text
            ret['uri'] = tree.xpath("/html/body/opensearchdescription/contact")[0].text
            ret['search'] = tree.xpath("/html/body/opensearchdescription/url")
            ret['language'] = tree.xpath("/html/body/opensearchdescription/language")[0].text
            ret['out_encoding'] = tree.xpath("/html/body/opensearchdescription/outputencoding")[0].text
            ret['in_encoding'] = tree.xpath("/html/body/opensearchdescription/inputencoding")[0].text
        except Exception as e:
            pass
        return ret

    @classmethod
    def get_books_displayed(cls):
        parser = lxml.etree.HTMLParser()
        html = cls.driver.page_source

        tree = lxml.etree.parse(StringIO(html), parser)
        books_rand = list()
        br = tree.xpath(
            "//div[contains(concat(' ', normalize-space(@class), ' '), ' random-books ')]"
            "//div[contains(concat(' ', normalize-space(@class), ' '), ' book ')]")
        for book_rand in br:
            ele = book_rand.getchildren()
            meta=ele[1].getchildren()
            book_r = dict()
            book_r['link'] = ele[0].getchildren()[0].attrib['href']
            book_r['read'] = bool(ele[0].getchildren()[0].xpath(
                ".//span[contains(concat(' ', normalize-space(@class), ' '), ' read ')"
                " or contains(concat(' ', normalize-space(@class), ' '), ' cover-check-badge ')]"))
            book_r['ele'] = cls.check_element_on_page((By.XPATH,"//a[@href='"+book_r['link']+"']//img"))
            book_r['id'] = book_r['link'][6:]
            book_r['title']= meta[0].getchildren()[0].text
            authors = meta[1].getchildren()
            book_r['author'] = [a.text for a in authors if a.text != '&' and a.attrib.get('class') != 'author-name author-hidden']
            book_r['author_ele'] = [cls.check_element_on_page((By.XPATH, "//div[contains(@class, 'random-books')]//a[@href='" + a.attrib['href'] + "']"), (By.CLASS_NAME, "random-books")) for a in authors if a.attrib.get('href')]

            if len(meta) >= 3:
                for met in meta[2:]:
                    element = met.getchildren()
                    if len(element):
                        if 'class' in element[0].attrib:
                            counter = 0
                            for rating in element:
                                if 'bi-star-fill' in rating.attrib.get('class', '').split():
                                    counter += 1
                            book_r['rating'] = counter
                        elif 'href' in element[0].attrib:
                            book_r['series'] = element[0].text.rstrip().lstrip()
                            book_r['series_index'] = element[0].tail.rstrip().lstrip().strip(')').lstrip('(')
                            book_r['series_ele'] = cls.check_element_on_page((By.XPATH,
                                                                              "//div[contains(@class, 'random-books')]//a[@href='" + element[0].attrib['href'] + "']"))
            books_rand.append(book_r)
        books = list()
        b = tree.xpath(
            "//div[contains(concat(' ', normalize-space(@class), ' '), ' load-more ')]"
            "//div[contains(concat(' ', normalize-space(@class), ' '), ' book ')]")
        for book in b:
            ele = book.getchildren()
            # ele[0] -> cover
            meta=ele[1].getchildren()
            bk = dict()
            bk['link'] = ele[0].getchildren()[0].attrib['href']
            bk['read'] = bool(ele[0].getchildren()[0].xpath(
                ".//span[contains(concat(' ', normalize-space(@class), ' '), ' read ')"
                " or contains(concat(' ', normalize-space(@class), ' '), ' cover-check-badge ')]"))
            bk['id'] = bk['link'][6:]
            bk['ele'] = cls.check_element_on_page(
                (By.XPATH, "//div[contains(@class, 'load-more')]//a[@href='" + bk['link'] + "']//img"))
            bk['title']= meta[0].getchildren()[0].text
            authors = meta[1].getchildren()
            bk['author'] = [a.text for a in authors if a.text != '&' and a.attrib.get('class') != 'author-name author-hidden']
            bk['author_ele'] = [cls.check_element_on_page((By.XPATH, "//div[contains(@class, 'load-more')]//a[@href='" + a.attrib['href'] + "']")) for a in authors if a.attrib.get('href')]

            if len(meta) >= 3:
                for met in meta[2:]:
                    element = met.getchildren()
                    if len(element):
                        if 'class' in element[0].attrib:
                            counter = 0
                            for rating in element:
                                if 'bi-star-fill' in rating.attrib.get('class', '').split():
                                    counter += 1
                            bk['rating'] = counter
                        elif 'href' in element[0].attrib:
                            bk['series'] = element[0].text.rstrip().lstrip()
                            bk['series_index'] = element[0].tail.rstrip().lstrip().strip(')').lstrip('(')
                            bk['series_ele'] = cls.check_element_on_page((By.XPATH,
                                                                              "//div[contains(@class, 'load-more')]//a[@href='" + element[0].attrib['href'] + "']"))
                        else:
                            bk['series'] = element[0].text.rstrip().lstrip()
                            bk['series_index'] = element[0].tail.rstrip().lstrip().strip(')').lstrip('(')
            books.append(bk)

        pages = tree.xpath(
            "//*[contains(concat(' ', normalize-space(@class), ' '), ' pagination ')]/a"
            " | //*[contains(concat(' ', normalize-space(@class), ' '), ' pagination ')]/li/a")
        pagination = None
        if len(pages):
            pagination = [p.text for p in pages]
        return [books_rand, books, pagination]

    @classmethod
    def get_list_books_displayed(cls, rating=False):
        # expects grid view
        grid = cls.check_element_on_page((By.ID, "list-button"), (By.CLASS_NAME, "filterheader"))
        if grid:
            index = 5
            link = 1
            sep = "/series"
        else:
            link = 3
            index = 2
            sep = cls.driver.find_element(By.XPATH, "//body").get_attribute("class")
            if sep == "langlist ":
                sep = "/language"
            elif sep == "catlist ":
                sep = "/category"
            elif sep == "serieslist ":
                sep = "/series"
            elif sep == "authorlist ":
                sep = "/author"
            elif sep == "catlist ":
                sep = "category"
            elif sep == "publisherlist ":
                sep = "/publisher"
            elif sep == "publisherlist ":
                sep = "/publisher"
            elif sep == "langlist ":
                sep = "/language"
            elif sep == "ratingslist ":
                sep = "/ratings"
            elif sep == "formatslist ":
                sep = "/formats"
        books = list()
        for retry in range(3):
            try:
                cls.driver.execute_script("return document.readyState")
                b = cls.driver.find_elements(By.XPATH, "//*[@id='list']/div")
                books = list()
                for book in b:
                    if not book.is_displayed():
                        continue
                    ele = book.find_elements(By.XPATH, ".//*")
                    bk = dict()
                    bk['x'] = book.location['x']
                    bk['y'] = book.location['y']
                    bk['link'] = ele[link].get_attribute('href')
                    bk['link'] = bk['link'][bk['link'].find(sep):]
                    bk['id'] = bk['link'].split('/')[-1] or "1"
                    if sep not in ["/language", "/formats"]:
                        try:
                            int(bk['id'])
                        except ValueError:
                            bk['id'] = "1"
                    if grid:
                        bk['ele'] = cls.check_element_on_page((By.XPATH,"//a[@href='"+bk['link']+"']//img"))
                        bk['count'] = None
                    else:
                        bk['count'] = ele[index-1].text
                        bk['ele'] = cls.check_element_on_page((By.XPATH,"//a[@href='"+bk['link']+"']"))
                    if not rating:
                        bk['title']= ele[index].text
                    else:
                        bk['title'] = str(len(book.find_elements(
                            By.XPATH, ".//*[contains(concat(' ', normalize-space(@class), ' '), ' bi-star-fill ')]")))
                    books.append(bk)
                break
            except StaleElementReferenceException:
                if retry == 2:
                    raise
                time.sleep(0.2)
        if grid:
            return sorted(books, key=cmp_to_key(cust_compare))
        return books

    def verify_order(self, page, index=-1, order=None):
        if order is None:
            order = {}
        if page in ["search", "shelf"]:
            list_elements = self.get_shelf_books_displayed()
        else:
            list_elements = self.goto_page(page)
        time.sleep(2)
        if index >= 0:
            if not len(list_elements):
                list_elements = self.get_list_books_displayed()
                list_elements[index]['ele'].click()
            else:
                if page == "nav_rate":
                    list_elements[index].find_element(By.XPATH, '..').click()
                else:
                    list_elements[index].click()
        for key, element in order.items():
            self.check_element_on_page((By.ID, key)).click()
            if page in ["search", "shelf"]:
                books = self.get_shelf_books_displayed()
            else:
                books = self.get_books_displayed()
            for index, expected_result in enumerate(element):
                if page in ["search", "shelf"]:
                    book_id = int(books[index]['id'])
                else:
                    book_id = int(books[1][index]['id'])
                self.assertEqual(book_id, expected_result, "Key sorting order wrong: " + key)

    def get_shelf_books_displayed(self):
        parser = lxml.etree.HTMLParser()
        html = self.driver.page_source
        tree = lxml.etree.parse(StringIO(html), parser)

        books = list()
        b = tree.xpath(
            "//div[contains(concat(' ', normalize-space(@class), ' '), ' display-flex ')]"
            "/div[contains(concat(' ', normalize-space(@class), ' '), ' book ')]")
        for book in b:
            ele = book.getchildren()
            # ele[0] -> cover
            meta=ele[1].getchildren()
            bk = dict()
            bk['link'] = ele[0].getchildren()[0].attrib['href']
            bk['read'] = bool(ele[0].getchildren()[0].xpath(
                ".//span[contains(concat(' ', normalize-space(@class), ' '), ' read ')"
                " or contains(concat(' ', normalize-space(@class), ' '), ' cover-check-badge ')]"))
            bk['id'] = bk['link'][6:]
            bk['ele'] = self.check_element_on_page((By.XPATH,"//a[@href='"+bk['link']+"']//img"))
            bk['title']= meta[0].getchildren()[0].text
            authors = meta[1].getchildren()
            bk['author'] = [a.text for a in authors if a.text != '&' and a.attrib.get('class') != 'author-name author-hidden']
            bk['author_ele'] = [self.check_element_on_page(
                (By.XPATH, "//a[@href='" + a.attrib['href'] + "']")) for a in authors  if a.attrib.get('href')]
            if len(meta) >= 3:
                for met in meta[2:]:
                    element = met.getchildren()
                    if len(element):
                        if 'class' in element[0].attrib:
                            counter = 0
                            for rating in element:
                                if 'bi-star-fill' in rating.attrib.get('class', '').split():
                                    counter += 1
                            bk['rating'] = counter
                        elif 'href' in element[0].attrib:
                            bk['series'] = element[0].text.rstrip().lstrip()
                            bk['series_index'] = element[0].tail.rstrip().lstrip().strip(')').lstrip('(')
                            bk['series_ele'] = self.check_element_on_page((By.XPATH,
                                                                              "//a[@href='" + element[0].attrib['href'] + "']"))

            books.append(bk)
        return books

    def get_order_shelf_list(self):
        parser = lxml.etree.HTMLParser()
        html = self.driver.page_source
        tree = lxml.etree.parse(StringIO(html), parser)

        books = list()
        b = tree.xpath("//*[@id='sortTrue']/div")
        for book in b:
            #ele = book.getchildren()
            # ele[0] -> cover
            meta=book.getchildren()[0].getchildren()[1]
            bk = dict()
            bk['id'] = book.attrib['id']
            #bk['link'] = ele[0].getchildren()[0].attrib['href']
            #bk['id'] = bk['link'][6:]
            bk['ele'] = self.check_element_on_page((By.ID,bk['id']))
            bk['title']= meta.text.strip()
            next = meta.getchildren()
            if len(next) == 2:
                bk['author'] = meta.getchildren()[1].tail.strip()
                bk['series'] = meta.getchildren()[0].tail.strip()
            else:
                bk['author'] = meta.getchildren()[0].tail.strip()
            books.append(bk)
        return books

    def check_deleted_book(self, book_id):
        root_url = "http://127.0.0.1:" + self.worker_port
        self.driver.get(root_url + "/book/" + str(book_id))
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        self.assertEqual(root_url + "/", self.driver.current_url)

    @classmethod
    def get_book_details(cls,id=-1, root_url=None):
        if root_url is None:
            root_url = "http://127.0.0.1:" + cls.worker_port
        ret = dict()
        if id > 0:
            cls.driver.get(root_url + "/book/" + str(id))
            ret['id'] = id
        WebDriverWait(cls.driver, 30).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".book-meta"))
        )
        if id <= 0:
            ret['id'] = int(cls.driver.current_url.split("/")[-1])
        try:
            parser = lxml.etree.HTMLParser()
            html = cls.driver.page_source

            tree = lxml.etree.parse(StringIO(html), parser)
            error = tree.find(".//*[@id='flash_danger']")
            if tree.find(".//*[@class='cover']//img") is None and error is not None:
                ret['error'] = ''.join(error.itertext()).strip()
                return ret
            reader = tree.findall(".//*[@aria-labelledby='read-in-browser']/li/a")
            ret['reader'] = [r.text for r in reader]

            title = tree.find(".//h2")
            if title is not None:
                ret['title'] = title.text
            author = tree.findall(".//*[@class='author']/a")
            ret['author'] = [aut.text for aut in author]

            ret['rating'] = len(tree.xpath(
                ".//*[contains(concat(' ', normalize-space(@class), ' '), ' rating ')]"
                "//*[contains(concat(' ', normalize-space(@class), ' '), ' bi-star-fill ')]"))

            languages = tree.findall(".//*[@class='languages']//span")
            if languages:
                only_lang = languages[0].text.split(': ')[1].lstrip()
                ret['languages'] = only_lang.split(', ')

            ids = tree.xpath(".//*[@class='identifiers']//*[self::a or self::span[@title or @data-identifier-value]]")
            ret['identifier'] = [
                {identifier.text: identifier.attrib['href'] if identifier.tag == 'a' else
                 identifier.get('data-identifier-value', identifier.get('title'))}
                for identifier in ids
            ]

            # find cover
            ret['cover'] = tree.find(".//*[@class='cover']//img").attrib['src']

            tags = tree.findall(".//*[@class='tags']//a")
            ret['tag'] = [tag.text for tag in tags]

            publishers = tree.findall(".//*[@class='publishers']//a")
            ret['publisher'] = [pub.text for pub in publishers]

            # Pubdate
            pubdate = tree.xpath(".//p[starts-with(text(),'Published:')]")
            if len(pubdate):
                ret['pubdate']= pubdate[0].text.lstrip('Published: ').strip()

            comment = tree.find(".//*[@class='comments']")
            ret['comment'] = ''
            if comment is not None:
                ret['comment'] = ''.join(
                    text.strip() for text in comment.xpath(
                        "./text() | ./*[not(self::h3)]//text()"))

            add_shelf = tree.findall(".//*[@id='add-to-shelves']//a")
            ret['add_shelf'] = [sh.text.strip().lstrip() for sh in add_shelf]

            del_shelf = tree.findall(".//*[@id='remove-from-shelves']//a")
            ret['del_shelf'] = [sh.text.strip().lstrip() for sh in del_shelf]

            ret['edit_enable'] = tree.find(".//*[@id='edit_book']") is not None

            ele = tree.xpath(".//*[starts-with(@id,'sendbtn')]")
            # bk['ele'] = cls.check_element_on_page((By.XPATH, "//a[@href='" + bk['link'] + "']/img"))
            if len(ele):
                all = tree.xpath(
                    ".//*[@aria-labelledby='send-to-ereader' or @aria-labelledby='sendbtn2']"
                    "/li/*[self::a or self::button]")
                if all:
                    ret['kindlebtn'] = cls.driver.find_element(By.ID, "sendbtn2")
                    ret['kindle'] = all
                else:
                    ret['kindlebtn'] = cls.driver.find_element(By.ID, "sendbtn")
                    ret['kindle'] = list(ele)
            else:
                ret['kindle'] = None
                ret['kindlebtn'] = None

            download1 = tree.findall(".//*[@aria-labelledby='btnGroupDrop1']//a")
            if not download1:
                download1 = tree.xpath(".//*[starts-with(@id,'btnGroupDrop')]")
                if download1:
                    ret['download'] = list()
                    for ele in download1:
                        ret['download'].append(ele.getchildren()[0].tail.strip())
            else:
                ret['download'] = [d.text for d in download1]

            element = cls.check_element_on_page((By.XPATH, ".//*[@id='have_read_cb']"))
            if element:
                ret['read']= element.is_selected()
            else:
                ret['read'] = None
            archive = cls.check_element_on_page((By.XPATH, ".//*[@id='archived_cb']"))
            if archive:
                ret['archived'] = archive.is_selected()
            else:
                ret['archived'] = None


            series = tree.xpath(".//*[contains(@href,'series')]/ancestor::p")
            if series:
                ret['series_all'] = ""
                ret['series_index'] = series[0].text[5:-3].strip()
                for ele in series[0].iter():
                    ret['series_all'] += ele.text
                    ret['series'] = ele.text

            cust_columns = tree.xpath(".//div[@class='real_custom_columns']")
            ret['cust_columns'] = list()
            if len(cust_columns) :      # we have custom columns
                for col in cust_columns: # .getchildren()[0].getchildren()[1:]:
                    element = dict()
                    if len(col.text.strip()):
                        if len(col.getchildren()):
                            element['Text'] = col.text.lstrip().split(':')[0]
                            value = col.getchildren()[0]
                            classes = value.attrib.get('class', '').split()
                            if 'bi-check' in classes or 'bi-check-lg' in classes:
                                element['value'] = 'ok'
                            elif 'bi-x' in classes or 'bi-x-lg' in classes:
                                element['value'] = 'remove'
                            else:
                                element['value'] = ''.join(value.itertext()).strip()
                            ret['cust_columns'].append(element)
                        elif ':' in col.text:
                            element['Text'] = col.text.lstrip().split(':')[0]
                            element['value'] = re.sub(r"\n\s+","", col.text.split(':')[1].strip())
                            # element['value'] = col.text.split(':')[1].strip()
                            ret['cust_columns'].append(element)
                        else:
                            pass
        except (AttributeError, IndexError, KeyError, TypeError, ValueError) as e:
            raise AssertionError(
                "Could not parse book details at {}".format(cls.driver.current_url)) from e
        return ret

    # works only if there is one format per book
    def download_book(self, id, user, password, format=""):
        self.get_book_details(id)
        element = self.check_element_on_page((By.XPATH, ".//*[starts-with(@id,'btnGroupDrop')]"))
        download_link = element.get_attribute("href")
        if not download_link:
            download_link = self.check_element_on_page(
                (By.XPATH, "//ul[@class='dropdown-menu']/li/a[contains(text(),'{}')]".format(format))).get_attribute(
                "href")
        r = requests.session()
        if user.lower() != "guest":
            login_page = r.get(f'http://127.0.0.1:{self.worker_port}/login', timeout=20)
            token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
            payload = {'username': user, 'password': password, 'submit': "", 'next': "/", "remember_me": "on",
                       "csrf_token": token.group(1)}
            r.post(f'http://127.0.0.1:{self.worker_port}/login', data=payload, timeout=20)
        resp = r.get(download_link, timeout=20)
        r.close()
        return resp.status_code, resp.content

    def queue_metadata_backup(self):
        self.goto_page("admin_setup")
        WebDriverWait(self.driver, 10).until(EC.presence_of_element_located((By.ID, "metadata_backup")))
        self._robust_click((By.ID, "metadata_backup"))
        WebDriverWait(self.driver, 20).until(EC.visibility_of_element_located((By.ID, "DialogFinished")))
        self._robust_click((By.ID, "DialogFinished"))
        self._wait_modal_hidden("StatusDialog")
        time.sleep(1)

    def wait_tasks(self, tasks, expected, task_text=None):
        required_task_text = []
        if isinstance(task_text, str):
            required_task_text = [task_text]
        elif isinstance(task_text, (list, tuple)):
            required_task_text = list(task_text)
        old_identities = {self._task_identity(item) for item in tasks}
        task_len = 0
        matched_len = 0
        i = 0
        while i < (10 * expected):
            time.sleep(2)
            task_len, ret = self.check_tasks(tasks)
            if not ret:
                i += 1
                continue
            if required_task_text:
                new_tasks = [
                    task for task in ret
                    if self._task_identity(task) not in old_identities
                ]
                matched_tasks = [
                    task for task in new_tasks
                    if all(text in task['task'] for text in required_task_text)
                ]
                finished_matched = [
                    task for task in matched_tasks
                    if task['result'] == 'Finished' or task['result'] == 'Failed'
                ]
                matched_len = len(finished_matched)
                if matched_len >= expected:
                    return matched_len, ret
            else:
                if task_len == expected:
                    if ret[-1]['result'] == 'Finished' or ret[-1]['result'] == 'Failed':
                        return task_len, ret
            i += 1
        if required_task_text:
            self.assertGreaterEqual(matched_len, expected)
        else:
            self.assertEqual(expected, task_len)

    @classmethod
    def check_tasks(cls, ref=None):
        if cls.goto_page('tasks'):
            time.sleep(2)
            parser = lxml.etree.HTMLParser()
            html = cls.driver.page_source

            tree = lxml.etree.parse(StringIO(html), parser)
            vals = tree.xpath("//table[@id='tasktable']/tbody/tr")
            val = list()
            table_type = tree.xpath("//table[@id='tasktable']/thead/tr/th/div[1]")
            admin = table_type[0].text.lower() == "user"
            for va in vals:
                try:
                    go = va.getchildren()
                    if admin:
                        val.append({'user':' '.join(go[0].itertext()),
                                    'task': ''.join(go[1].itertext()),
                                    'result': ''.join(go[2].itertext()),
                                    'progress': ''.join(go[3].itertext()),
                                    'duration': ''.join(go[4].itertext()),
                                    'start':''.join(go[5].itertext()),
                                    'message': ''.join(go[6].itertext())}
                        )
                    else:
                        val.append({'user': None,
                                    'task': ''.join(go[0].itertext()),
                                    'result': ''.join(go[1].itertext()),
                                    'progress': ''.join(go[2].itertext()),
                                    'duration': ''.join(go[3].itertext()),
                                    'start': ''.join(go[4].itertext()),
                                    'message': ''.join(go[5].itertext())}
                        )
                except IndexError:
                    pass
            if isinstance(ref, list):
                counter = 0
                cp = [cls._task_identity(item) for item in ref]
                for i in val:
                    identity = cls._task_identity(i)
                    if identity in cp:
                        cp.pop(cp.index(identity))
                        counter += 1
                return (len(val) - counter), val
            return val
        else:
            return False

    @staticmethod
    def _task_identity(task):
        return (
            task.get('user'),
            task.get('task'),
            task.get('start'),
        )

    @classmethod
    def select_date_with_editor(cls, element, delete_element, target_date):
        if target_date == "":
            cls.check_element_on_page((By.ID, delete_element)).click()
        else:
            dates = target_date.split('/')
            month_names = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
                           'October', 'November', 'December']
            cls.check_element_on_page((By.ID, element)).click()
            month_year = cls.check_element_on_page((By.CLASS_NAME, 'datepicker-switch')).text.split(' ')
            if month_year[1] != dates[2] or month_year[0] != month_names[int(dates[1]) - 1]:
                cls.check_element_on_page((By.CLASS_NAME, 'datepicker-switch')).click()
                if month_year[1] != dates[2]:
                    cls.driver.find_element(By.XPATH,
                        "//div[@class='datepicker-months']//th[@class='datepicker-switch']").click()
                    year_range = cls.driver.find_element(By.XPATH,
                        "//div[@class='datepicker-years']//th[@class='datepicker-switch']").text.split('-')
                    if dates[2] < year_range[0] or dates[2] > year_range[1]:
                        if dates[2] < year_range[0]:
                            while dates[2] < year_range[0]:
                                cls.driver.find_element(By.XPATH,
                                    "//div[@class='datepicker-years']//th[@class='prev']").click()
                                year_range = cls.driver.find_element(By.XPATH,
                                    "//div[@class='datepicker-years']//th[@class='datepicker-switch']").text.split('-')
                        else:
                            while dates[2] > year_range[1]:
                                cls.driver.find_element(By.XPATH,
                                    "//div[@class='datepicker-years']//th[@class='next']").click()
                                year_range = cls.driver.find_element(By.XPATH,
                                    "//div[@class='datepicker-years']//th[@class='datepicker-switch']").text.split('-')
                    years = cls.driver.find_elements(By.XPATH, "//span[starts-with(@class,'year')]")
                    for y in years:
                        if y.text == dates[2]:
                            y.click()
                            break
                months = cls.driver.find_elements(By.CLASS_NAME, "month")
                months[int(dates[1]) - 1].click()
            days = cls.driver.find_elements(By.XPATH, "//td[starts-with(@class,'day')]")
            days[int(dates[0]) - 1].click()
            webdriver.ActionChains(cls.driver).send_keys(Keys.ESCAPE).perform()

    @classmethod
    def edit_book(cls, id=-1, content=dict(), custom_content=dict(), detail_v=False, root_url=None,
                  save_timeout=15):
        if root_url is None:
            root_url = f'http://127.0.0.1:{cls.worker_port}'
        if id > 0:
            cls.driver.get(root_url + "/admin/book/" + str(id))
        edit_form = cls.check_element_on_page((By.ID, "book_edit_frm"), timeout=10)

        if custom_content:
            # Handle custom columns:
            parser = lxml.etree.HTMLParser()
            html = cls.driver.page_source

            tree = lxml.etree.parse(StringIO(html), parser)

            cust_columns = tree.xpath("//*[starts-with(@for,'custom_column')]")
            if cust_columns:
                for col in cust_columns:
                    element = dict()
                    element['label'] = col.text
                    element['index'] = col.attrib['for']
                    if element['label'] in custom_content:
                        if element['label'] == 'Custom Date Column 人物':
                            cls.select_date_with_editor('custom_column_2', 'custom_column_2_delete',
                                                        custom_content['Custom Date Column 人物'])
                        elif col.getnext().tag == 'select':
                            select = Select(cls.driver.find_element(By.ID, element['index']))
                            select.select_by_visible_text(custom_content[element['label']])
                        elif col.getnext().tag == 'input':
                            edit = cls.check_element_on_page((By.ID, element['index']))
                            edit.send_keys(Keys.CONTROL, "a")
                            edit.send_keys(Keys.DELETE)
                            edit.send_keys(custom_content[element['label']])
                        elif col.getnext().tag == 'textarea':
                            cls.driver.switch_to.frame(element['index'] + "_ifr")
                            ele = cls.check_element_on_page((By.ID, 'tinymce'))
                            ele.clear()
                            ele.send_keys(custom_content[element['label']])
                            cls.driver.switch_to.default_content()

        if 'local_cover' in content:
            local_cover = cls.check_element_on_page((By.ID, 'btn-upload-cover'))
            local_cover.send_keys(content['local_cover'])
            content.pop('local_cover')

        if 'rating' in content:
            # Set the value via the rating widget (falls back to the plain input), setting only the value attribute
            # doesn't change the submitted value as soon as the input value was touched by the widget
            cls.driver.execute_script(
                "var input = arguments[0]; var value = String(arguments[1]);"
                "var widget = window.jQuery ? jQuery(input).data('rating') : null;"
                "if (widget) { widget.setValue(value); }"
                "input.value = value; input.setAttribute('value', value);",
                cls.driver.find_element(By.ID, "rating"), content['rating'])
            content.pop('rating')

        if 'comments' in content:
            cls.driver.switch_to.frame("comments_ifr")
            ele = cls.check_element_on_page((By.ID, 'tinymce'))
            ele.clear()
            ele.send_keys(content['comments'])
            cls.driver.switch_to.default_content()
            content.pop('comments')


        for element, key in enumerate(content):
            if key == 'pubdate':
                continue
            ele = cls.check_element_on_page((By.ID, key))
            ele.send_keys(Keys.CONTROL, "a")
            ele.send_keys(Keys.DELETE)
            if ele.get_attribute('value') != '':
                print("clear didn't work")
            ele.send_keys(content[key])

        if 'pubdate' in content:
            cls.select_date_with_editor('pubdate', 'pubdate_delete', content['pubdate'])

        # detail_v=True: stay on edit page after save (uncheck "View Book on Save"), otherwise show book details
        detail_view = cls.check_element_on_page((By.NAME, "detail_view"))
        if detail_view and detail_view.is_selected() == bool(detail_v):
            # click the visible label wrapping the checkbox, it's the regular user hit area
            cls._robust_click((By.XPATH, "//input[@name='detail_view']/ancestor::label[1]"))
            WebDriverWait(cls.driver, 5).until(lambda d: detail_view.is_selected() != bool(detail_v),
                                               "View Book on Save checkbox not toggled")

        form_valid = edit_form and cls.driver.execute_script("return arguments[0].checkValidity();", edit_form)
        cls._robust_click((By.ID, "submit"))
        if form_valid:
            # wait for the page to be reloaded, otherwise following checks run on the old page
            WebDriverWait(cls.driver, save_timeout).until(EC.staleness_of(edit_form))
            WebDriverWait(cls.driver, 10).until(
                lambda d: d.execute_script("return document.readyState") == "complete")
        return

    def add_identifier(self, key, value):
        add_button = self.check_element_on_page((By.ID, "add-identifier-line"))
        if not add_button:
            return False
        add_button.click()
        try:
            key_input = self.driver.find_elements(By.XPATH, "//input[starts-with(@name, 'identifier-type-')]")[-1]
        except Exception:
            return False
        try:
            value_input = self.driver.find_elements(By.XPATH, "//input[starts-with(@name, 'identifier-val-')]")[-1]
        except Exception:
            return False
        key_input.send_keys(key)
        value_input.send_keys(value)
        return key_input.get_attribute("name").split('-')[-1]

    def edit_identifier_value(self, key, value):
        value_input = self.check_element_on_page((By.XPATH, "//input[starts-with(@name, 'identifier-val-" + key + "')]"))
        if not value_input:
            return False
        value_input.send_keys(Keys.CONTROL, "a")
        value_input.send_keys(Keys.DELETE)
        value_input.send_keys(value)
        return True

    def edit_identifier_key(self, key_old, key_new):
        key_input = self.check_element_on_page((By.XPATH, "//input[starts-with(@name, 'identifier-type-" + key_old + "')]"))
        if not key_input:
            return False
        key_input.send_keys(Keys.CONTROL, "a")
        key_input.send_keys(Keys.DELETE)
        key_input.send_keys(key_new)
        return True

    def get_identifier_value(self, key):
        value = self.check_element_on_page((By.XPATH, "//input[starts-with(@name, 'identifier-val-" + key + "')]"))
        if not value:
            return False
        return value.get_attribute('value')

    def delete_identifier(self, key):
        delete_button = self.check_element_on_page((By.XPATH, "//tr[td/input[@name='identifier-type-" + key + "']]/td/a"))
        if not delete_button:
            return False
        delete_button.click()
        return True

    def delete_book(self, id, root_url=None):
        if root_url is None:
            root_url = f"http://127.0.0.1:{self.worker_port}"
        if id != -1:
            self.get_book_details(id, root_url)
            self._robust_click(self.check_element_on_page((By.ID, "edit_book"), timeout=10))
        self._robust_click(self.check_element_on_page((By.ID, "delete"), timeout=10))
        WebDriverWait(self.driver, 10).until(EC.element_to_be_clickable((By.ID, "delete_confirm")))
        self._robust_click((By.ID, "delete_confirm"))
        self._wait_modal_hidden("deleteModal")
        time.sleep(2)

    def delete_book_format(self, id, format):
        self.get_book_details(id)
        self._robust_click(self.check_element_on_page((By.ID, "edit_book"), timeout=10))
        b = self.check_element_on_page((By.XPATH, "//*[@data-delete-format='" + format.upper() + "']"))
        if not b:
            return False
        self._robust_click(b)
        try:
            WebDriverWait(self.driver, 10).until(EC.element_to_be_clickable((By.ID, "delete_confirm")))
        except TimeoutException:
            return False
        self._robust_click((By.ID, "delete_confirm"))
        self._wait_modal_hidden("deleteModal")
        time.sleep(2)
        return True

    def goto_list_page(self, page):
        if page == 1:
            return True
        pages = self.driver.find_elements(By.CLASS_NAME, "page-item")
        for p in pages:
            if p.text == str(page):
                if 'active' not in p.get_attribute('class'):
                    ele = p.find_element(By.XPATH, './a')
                    ele.click()
                return True
        return False

    def get_books_list(self, page=1):
        # get current page
        if not page == -1:
            self.goto_page('nav_list')
            time.sleep(2)
            if not self.goto_list_page(page):
                return False
        else:
            time.sleep(1)
        header_edit = list()
        WebDriverWait(self.driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "#books-table tbody tr")))
        header = [head for head in self.driver.find_elements(
            By.CSS_SELECTOR, "#books-table thead tr th") if head.is_displayed()]
        for cnt, head in enumerate(header):
            header_edit.insert(cnt, dict())
            header_edit[cnt]['sort'] = head.find_element(By.XPATH, "./div[starts-with(@class, 'th-inner')]")
            if header_edit[cnt]['sort'].text == "":
                header_edit[cnt]['text'] = "selector"
            else:
                header_edit[cnt]['text'] = header_edit[cnt]['sort'].text.split('\n')[-1]

        rows = self.driver.find_elements(By.CSS_SELECTOR, "#books-table tbody tr[data-index]")
        table = list()
        ret = dict()
        for element in rows:
            ele = dict()
            row_elements = element.find_elements(By.XPATH, "./td")
            for cnt, el in enumerate(row_elements):
                click_element = el.find_elements(By.XPATH, "./a | ./label/input | ./div | ./input")
                if click_element and len(click_element):
                    click_element = click_element[0]
                else:
                    click_element = el
                index = header_edit[cnt]['text']
                if click_element.text == "" and click_element.tag_name == "a":
                    element_text = "+" if "bi-plus-lg" in click_element.find_elements(By.XPATH, "./span")[0].get_attribute('class') else ""
                else:
                    element_text = el.text
                ele[index] = {'element': click_element, 'sort': header_edit[cnt]['sort'], 'text': element_text}
            table.append(ele)

        ret['pagination'] = dict()
        if self.check_element_on_page((By.CLASS_NAME, "pagination")):
            pages = self.driver.find_elements(By.CLASS_NAME, "page-item")
            for page in pages:
                active = 'active' in page.get_attribute('class')
                disabled = "disabled" in page.get_attribute('class')
                ret['pagination'][page.text] = {'link': page.find_element(By.XPATH, './a'), 'active': active, 'disabled': disabled}
        ret['table'] = table
        ret['column'] = self.check_element_on_page((By.XPATH, "//*[@aria-label='Columns']"))
        toolbar = ret['column'].find_element(By.XPATH, "ancestor::div[contains(@class, 'columns')]")
        ret['column_elements'] = toolbar.find_elements(By.CSS_SELECTOR, ".dropdown-menu label input")
        ret['column_texts'] = toolbar.find_elements(By.CSS_SELECTOR, ".dropdown-menu label span")
        ret['search'] = self.check_element_on_page((By.CLASS_NAME, "search-input"))
        ret['remove-btn'] = self.check_element_on_page((By.ID, "book_delete_selection"))
        ret['merge-btn'] = self.check_element_on_page((By.ID, "merge_books"))
        ret['title_sort'] = self.check_element_on_page((By.ID, "autoupdate_titlesort"))
        ret['author_sort'] = self.check_element_on_page((By.ID, "autoupdate_authorsort"))
        return ret

    def edit_table_select(self, table_select, new_value, cancel=False):
        cell = table_select.find_element(By.XPATH, "ancestor::td")
        table_select.click()
        editor = WebDriverWait(self.driver, 10).until(
            lambda driver: next((element for element in cell.find_elements(
                By.CSS_SELECTOR, ".editable-container select")
                if element.is_displayed() and element.is_enabled()), False))
        select = Select(editor)
        select.select_by_visible_text(new_value)
        editor.find_element(By.XPATH, "ancestor::form").find_element(
            By.CLASS_NAME, "editable-cancel" if cancel else "editable-submit").click()
        WebDriverWait(self.driver, 10).until(EC.invisibility_of_element(editor))

    def edit_table_element(self, table_element, new_value, cancel=False):
        cell = table_element.find_element(By.XPATH, "ancestor::td")
        table_element.click()
        element = WebDriverWait(self.driver, 10).until(
            lambda driver: next((element for element in cell.find_elements(
                By.CSS_SELECTOR, ".editable-container input")
                if element.is_displayed() and element.is_enabled()), False))
        element.clear()
        element.send_keys(new_value)
        element.find_element(By.XPATH, "ancestor::form").find_element(
            By.CLASS_NAME, "editable-cancel" if cancel else "editable-submit").click()
        WebDriverWait(self.driver, 10).until(
            lambda driver: EC.invisibility_of_element(element)(driver) or any(
                error.is_displayed() and error.text for error in cell.find_elements(
                    By.CSS_SELECTOR, ".editable-error-block")) or element.get_property("validationMessage"))

    def edit_table_html(self, table_element, new_value, cancel=False):
        table_element.click()
        container = WebDriverWait(self.driver, 10).until(
            lambda driver: next((element for element in driver.find_elements(
                By.CLASS_NAME, "editable-container") if element.is_displayed()), False))
        frame = WebDriverWait(self.driver, 10).until(
            lambda driver: next((element for element in container.find_elements(
                By.CLASS_NAME, "wysihtml5-sandbox") if element.is_displayed()), False))
        try:
            self.driver.switch_to.frame(frame)
            editor = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "body.wysihtml5-editor[contenteditable='true']")))
            # Wysihtml5 focuses its iframe itself; clicking the body can dismiss
            # the editable popup and discard Firefox's current frame.
            editor.send_keys(Keys.CONTROL, "a")
            editor.send_keys(Keys.BACKSPACE)
            if new_value:
                editor.send_keys(new_value)
        finally:
            self.driver.switch_to.default_content()
        container.find_element(By.CSS_SELECTOR, "." + (
            "editable-cancel" if cancel else "editable-submit")).click()
        WebDriverWait(self.driver, 10).until(EC.invisibility_of_element(frame))

    def get_user_table(self, page=1):
        # get current page
        if not page == -1:
            self.goto_page('user_list')
            time.sleep(2)
            if not self.goto_list_page(page):
                return False
        else:
            time.sleep(1)
        # header = self.driver.find_elements(By.XPATH, "//thead/tr/th/div[starts-with(@class, 'th-inner')]")
        header_edit = list()
        WebDriverWait(self.driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "#user-table tbody tr")))
        header = [head for head in self.driver.find_elements(
            By.CSS_SELECTOR, "#user-table thead tr th") if head.is_displayed()]
        for cnt, head in enumerate(header):
            header_edit.insert(cnt, dict())
            header_edit[cnt]['sort'] = head.find_element(By.XPATH, "./div[starts-with(@class, 'th-inner')]")
            if head.get_attribute("data-field") == "locale":
                header_edit[cnt]['text'] = head.text.split("\n")[-1]
                header_edit[cnt]['element'] = head.find_element(By.XPATH, ".//div/select")
            elif head.get_attribute("data-field") == "default_language":
                header_edit[cnt]['text'] = head.text.split("\n")[-1]
                header_edit[cnt]['element'] = head.find_element(By.XPATH, ".//div/select")
            elif head.get_attribute("data-field") in ["role", "sidebar_view"]:
                if head.get_attribute("data-field") == "role":
                    header_edit[cnt]['text'] = head.get_attribute("data-field") + "_" + \
                                               head.find_element(By.XPATH, "./div").text.split("\n")[2]
                else:
                    header_edit[cnt]['text'] = head.find_element(By.XPATH, "./div").text.split("\n")[2]
                header_edit[cnt]['element'] = head.find_elements(By.XPATH, ".//div[contains(@class,'form-check')]//input")
            elif head.get_attribute("data-field") in ["denied_tags", "allowed_tags"]:
                try:
                    header_edit[cnt]['element'] = head.find_element(By.XPATH,
                        ".//div[contains(@class,'multi_select')]")
                    header_edit[cnt]['text'] = head.find_elements(By.XPATH, "./div")[1].text
                except NoSuchElementException:
                    header_edit[cnt]['text'] = ""
            else:
                if header_edit[cnt]['sort'].text == "":
                    header_edit[cnt]['text'] = "selector"
                else:
                    header_edit[cnt]['text'] = header_edit[cnt]['sort'].text.split('\n')[-1]

        rows = self.driver.find_elements(By.CSS_SELECTOR, "#user-table tbody tr[data-index]")

        table = list()
        ret = dict()
        for element in rows:
            ele = dict()
            row_elements = element.find_elements(By.XPATH, "./td")
            for cnt, el in enumerate(row_elements):
                click_element = el.find_elements(By.XPATH, "./a | ./label/input | ./div | ./button | ./input")
                if click_element and len(click_element):
                    click_element = click_element[0]
                else:
                    click_element = el
                index = header_edit[cnt]['text']
                if click_element.text == "" and click_element.tag_name == "a":
                    try:
                        element_text = "+" if "bi-plus-lg" in click_element.find_elements(By.XPATH, "./span")[0].get_attribute('class') else ""
                    except:
                        element_text = ""
                else:
                    element_text = el.text
                ele[index] = {'element': click_element, 'sort': header_edit[cnt]['sort'], 'text': element_text}
            table.append(ele)

        ret['pagination'] = dict()
        if self.check_element_on_page((By.CLASS_NAME, "pagination")):
            pages = self.driver.find_elements(By.CLASS_NAME, "page-item")
            for page in pages:
                active = 'active' in page.get_attribute('class')
                disabled = "disabled" in page.get_attribute('class')
                ret['pagination'][page.text] = {'link': page.find_element(By.XPATH, './a'), 'active': active, 'disabled': disabled}
        ret['table'] = table
        ret['header'] = header_edit
        ret['column'] = self.check_element_on_page((By.XPATH, "//*[@aria-label='Columns']"))
        toolbar = ret['column'].find_element(By.XPATH, "ancestor::div[contains(@class, 'columns')]")
        ret['column_elements'] = toolbar.find_elements(By.CSS_SELECTOR, ".dropdown-menu label input")
        ret['column_texts'] = toolbar.find_elements(By.CSS_SELECTOR, ".dropdown-menu label span")
        ret['search'] = self.check_element_on_page((By.CLASS_NAME, "search-input"))
        ret['remove-btn'] = self.check_element_on_page((By.ID, "user_delete_selection"))
        return ret


    @classmethod
    def get_convert_book(cls, id=-1, root_url=None):
        if root_url is None:
            root_url = f'http://127.0.0.1:{cls.worker_port}'
        if id > 0:
            cls.driver.get(root_url + "/admin/book/" + str(id))
        cls.check_element_on_page((By.ID,"book_edit_frm"))
        parser = lxml.etree.HTMLParser()
        html = cls.driver.page_source

        tree = lxml.etree.parse(StringIO(html), parser)
        ret = dict()
        ret['from_book'] = tree.findall(".//select[@id='book_format_from']/option")
        ret['to_book'] = tree.findall(".//select[@id='book_format_to']/option")
        if not ret['from_book'] and not ret['to_book']:
            ret['btn_from'] = False
            ret['btn_to'] = False
        else:
            ret['btn_from'] = cls.check_element_on_page((By.XPATH, ".//select[@id='book_format_from']"))
            ret['btn_to'] = cls.check_element_on_page((By.XPATH, ".//select[@id='book_format_to']"))
        return ret

    def search(self, term):
        field = self.check_element_on_page((By.ID, "query"))
        if field:
            field.clear()
            field.send_keys(term)
            send = self.check_element_on_page((By.ID, "query_submit"))
            if send:
                send.click()
                return self.get_shelf_books_displayed()
        return False

    def select_tom_select_options(self, container, option_texts):
        if isinstance(option_texts, str):
            option_texts = [option_texts]

        for option_text in option_texts:
            control = WebDriverWait(self.driver, 10).until(
                lambda driver: next((element for element in container.find_elements(
                    By.CSS_SELECTOR, ".ts-control input")
                    if element.is_displayed() and element.is_enabled()), False))
            control.click()
            control.send_keys(Keys.CONTROL, "a")
            control.send_keys(Keys.BACKSPACE)
            control.send_keys(option_text)
            option = WebDriverWait(self.driver, 10).until(
                lambda driver: next((candidate for candidate in container.find_elements(
                    By.CSS_SELECTOR, ".ts-dropdown [role='option']")
                    if candidate.is_displayed() and candidate.text.strip() == option_text), False),
                message="TomSelect option not found: {}".format(option_text))
            option.click()
        if option_texts:
            control.send_keys(Keys.ESCAPE)

    # currently only title, author, comment
    def adv_search(self, term_dict, get=False):
        if self.goto_page('adv_search'):
            if get:
                inc_tags = self.driver.find_elements(By.XPATH, "//select[@id='include_tag']/option")
                exc_tags = self.driver.find_elements(By.XPATH, "//select[@id='exclude_tag']/option")
                inc_series = self.driver.find_elements(By.XPATH, "//select[@id='include_serie']/option")
                exc_series = self.driver.find_elements(By.XPATH, "//select[@id='exclude_serie']/option")
                inc_languages = self.driver.find_elements(By.XPATH, "//select[@id='include_language']/option")
                exc_languages = self.driver.find_elements(By.XPATH, "//select[@id='exclude_language']/option")
                inc_extensions = self.driver.find_elements(By.XPATH, "//select[@id='include_extension']/option")
                exc_extensions = self.driver.find_elements(By.XPATH, "//select[@id='exclude_extension']/option")
                inc_shelf = self.driver.find_elements(By.XPATH, "//select[@id='include_shelf']/option")
                exc_shelf = self.driver.find_elements(By.XPATH, "//select[@id='exclude_shelf']/option")

                cust_columns = self.driver.find_elements(By.XPATH, "//label[starts-with(@for, 'custom_')]")
                ret = dict()
                if len(cust_columns):  # we have custom columns
                    for col in cust_columns:
                        ret[col.text]= cust_columns[0].find_element(By.XPATH, ".//following-sibling::*")

                return {'include_tags':inc_tags,
                        'exclude_tags':exc_tags,
                        'include_serie': inc_series,
                        'exclude_serie': exc_series,
                        'include_language': inc_languages,
                        'exclude_language': exc_languages,
                        'include_extension': inc_extensions,
                        'exclude_extension': exc_extensions,
                        'include_shelf': inc_shelf,
                        'exclude_shelf': exc_shelf,
                        'cust_columns': ret
                        }
            else:
                text_inputs = ['title', 'authors', 'publisher', 'comments',
                               'custom_column_10', 'custom_column_1', 'custom_column_6',
                               'custom_column_5', "custom_column_4_low", "custom_column_4_high",
                               "custom_column_8_low", "custom_column_8_high"]
                date_inputs = ["publishstart", "publishend", 'custom_column_2_start', "custom_column_2_end"]
                selects = ['custom_column_9', 'custom_column_3', "read_status"]
                multi_selects = ['include_tag', 'exclude_tag', 'include_serie',
                                'exclude_serie', 'include_language', 'exclude_language', 'include_extension',
                                'exclude_extension', 'include_shelf', 'exclude_shelf']
                process_text = dict()
                process_checkboxes = dict()
                process_select = dict()
                process_mulitselect = dict()
                process_date = dict()

                # check if checkboxes are in list and separate lists
                for element, key in enumerate(term_dict):
                    if key in text_inputs:
                        process_text[key] = term_dict[key]
                    elif key in selects:
                        process_select[key] = term_dict[key]
                    elif key in date_inputs:
                        process_date[key] = term_dict[key]
                    elif key in multi_selects:
                        process_mulitselect[key] = term_dict[key]
                    else:
                        process_checkboxes[key] = term_dict[key]

                for element, key in enumerate(process_date):
                    self.select_date_with_editor(key, key + '_delete',
                                                process_date[key])

                for element, key in enumerate(process_text):
                    ele = self.driver.find_element(By.ID, key)
                    ele.clear()
                    ele.send_keys(process_text[key])

                for element, key in enumerate(process_select):
                    select = Select(self.driver.find_element(By.ID, key))
                    select.select_by_visible_text(process_select[key])

                for element, key in enumerate(process_mulitselect):
                    select = self.driver.find_element(By.ID, key)
                    self.select_tom_select_options(select.find_element(By.XPATH, ".."),
                                                   process_mulitselect[key])
                    #select.select_by_visible_text(process_mulitselect[key])

                for element, key in enumerate(process_checkboxes):
                    ele = self.driver.find_element(By.XPATH,
                                                   "//input[@value = '" + process_checkboxes[key] +
                                                   "' and starts-with(@id, '" + key + "') ]/..")
                    ele.click()
                self.check_element_on_page((By.ID, "adv_submit")).click()
                return self.get_shelf_books_displayed()
        return False

    def find_metadata_results(self):
        entries = self.driver.find_elements(By.CSS_SELECTOR, "#book-list > li[data-related]")
        result = []
        for entry in entries:
            if entry.is_displayed():
                res=dict()
                res['cover_element'] = entry.find_element(By.CLASS_NAME, "img-fluid")
                res['cover'] = res['cover_element'].get_attribute('src')
                res['source'] = entry.find_element(By.CLASS_NAME, "meta_source").get_attribute('href')
                try:
                    res['author'] = entry.find_element(By.CLASS_NAME, "meta_author").text[7:]
                except Exception:
                    res['author'] = ""
                try:
                    res['publisher'] = entry.find_element(By.CLASS_NAME, "meta_publisher").text[10:]
                except Exception:
                    res['publisher'] = ""
                '''try:
                    comments = entry.find_element(By.CLASS_NAME, "meta_description").text[13:]
                except Exception:
                    res['comments'] = ""'''
                title = entry.find_element(By.CLASS_NAME, "meta_title")
                res['title'] = title.text
                res['title_link'] = title.get_attribute('href')
                result.append(res)
        return result
