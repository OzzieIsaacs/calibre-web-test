#!/usr/bin/env python
# -*- coding: utf-8 -*-
import shutil
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from PIL import Image, ImageDraw
import re
import requests
import subprocess
import json
from config_test import CALIBRE_WEB_PATH, BOOT_TIME, VENV_PYTHON, base_path, TEST_OS
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.firefox.options import Options
from subproc_wrapper import process_open
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
import time
import errno
import psutil
from helper_environment import environment
from psutil import process_iter
import os
import sys
import socket
import importlib
import datetime
import smtplib
from html import escape
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
import zipfile
from bs4 import BeautifulSoup
import codecs
try:
    from config_email import E_MAIL_ADDRESS, E_MAIL_SERVER_ADDRESS, STARTSSL, EMAIL_SERVER_PORT
    from config_email import E_MAIL_LOGIN, E_MAIL_PASSWORD
    if E_MAIL_ADDRESS != '' and E_MAIL_SERVER_ADDRESS != '' and E_MAIL_LOGIN != '' and E_MAIL_PASSWORD != '':
        email_config = True
    else:
        email_config = False
        print('config_email.py E-Mail not configured')
except ImportError:
    email_config = False

try:
    from config_email import SERVER_PASSWORD, SERVER_NAME, SERVER_FILE_DESTINATION, SERVER_USER, SERVER_PORT
    if SERVER_PASSWORD != '' and SERVER_NAME != '' and SERVER_FILE_DESTINATION != '' and SERVER_USER != '':
        server_config = True
    else:
        print('config_email.py Server not configured')
        server_config = False
except ImportError:
    server_config = False

try:
    from config_email import SERVER_MOVE
    move_config = True
except ImportError:
    move_config = False

try:
    import paramiko
except ImportError:
    print('Create config_email.py file to email finishing message')
    server_config = False

if os.name != 'nt':
    from signal import SIGKILL
else:
    from signal import SIGTERM as SIGKILL

try:
    import pycurl
    from io import BytesIO
    curl_available = True
except ImportError:
    pycurl = None
    BytesIO = None
    curl_available = False

DEFAULT_EPUB = os.path.join(base_path, "files", "book.epub")


def is_port_in_use(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port))
    except socket.error as e:
        if e.errno == errno.EADDRINUSE:
            return True
        else:
            return False
    s.close()
    return False


# Function to return IP address
def get_Host_IP():
    if os.name != 'nt':
        addrs = psutil.net_if_addrs()
        for ele, key in enumerate(addrs):
            if key != 'lo':
                if addrs[key][0][2]:
                    return addrs[key][0][1]
    else:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            # doesn't even have to be reachable
            s.connect(('10.255.255.255', 1))
            IP = s.getsockname()[0]
        except Exception:
            IP = '127.0.0.1'
        finally:
            s.close()
        return IP


def debug_startup(inst, __, ___, login=True, host="http://127.0.0.1", port="8083", env=None):
    # create a new Firefox session
    inst.driver = webdriver.Firefox()
    # inst.driver.implicitly_wait(BOOT_TIME)
    inst.driver.maximize_window()

    # navigate to the application home page
    wait_for_reboot(host + ":" + port)
    inst.driver.get(host)
    WebDriverWait(inst.driver, 5).until(EC.title_contains("Calibre-Web"))
    inst.login("admin", "admin123")
    # login
    if not login:
        inst.logout()

def wait_for_reboot(address):
    i = 0
    time.sleep(3)
    while i < BOOT_TIME:
        time.sleep(1)
        try:
            requests.get(address, timeout=1)
        except Exception:
            i += 1
            continue
        break


def copy_calibre_web_for_test(app_dir):
    # copy cps path
    cps_dest = os.path.join(app_dir, "cps")
    cps_src = os.path.join(CALIBRE_WEB_PATH, "cps")
    try:
        shutil.copytree(cps_src, cps_dest, dirs_exist_ok=True)
        for fi in ["cps.py", "requirements.txt", "optional-requirements.txt"]:
            fi_dest = os.path.join(app_dir, fi)
            fi_src = os.path.join(CALIBRE_WEB_PATH, fi)
            shutil.copy(fi_src, fi_dest)
    except Exception as ex:
        print(ex)


def startup(inst, pyVersion, config, login=True, host="http://127.0.0.1", port="8083", app_dir = "",
            env=None, parameter=None, work_path=None, only_startup=False, only_metadata=False,
            split=False, lib_path="", lib_dest="", local_ssl=True, metadata_fixtures=False):
    copy_calibre_web_for_test(app_dir)
    use_metadata_fixtures = metadata_fixtures and os.environ.get("CWT_LIVE_METADATA") != "1"
    if use_metadata_fixtures:
        fixture = os.path.join(base_path, "metadata_provider_fixture.py")
        for provider in ("google", "comicvine", "amazon", "scholar"):
            shutil.copy(fixture, os.path.join(app_dir, "cps", "metadata_provider", provider + ".py"))
    if not only_metadata:
        try:
            if not split:
                shutil.copytree(os.path.join(base_path, 'Calibre_db'), lib_dest, dirs_exist_ok=True)
            else:
                if not lib_path:
                    print('No location for split library path given')
                # target_location = os.path.join(base_path, 'Calibre_db', lib_path)
                shutil.rmtree(lib_path, ignore_errors=True)
                shutil.copytree(os.path.join(base_path, 'Calibre_db'), lib_path)
                # os.makedirs(lib_dest)
                shutil.move(os.path.join(lib_path, "metadata.db"), os.path.join(lib_dest, "metadata.db"))
        except FileExistsError:
            print('Test DB already present, might not be a clean version')
    else:
        try:
            shutil.copy(os.path.join(base_path, 'Calibre_db', 'metadata.db'), os.path.join(lib_dest,
                                                                                           'metadata.db'))
        except FileExistsError:
            print('Metadata.db already present, might not be a clean version')
    command = [pyVersion, os.path.join(app_dir, u'cps.py')]
    my_env = os.environ.copy()
    if use_metadata_fixtures:
        cover = BytesIO()
        Image.new("RGB", (300, 400), (220, 40, 40)).save(cover, format="JPEG")
        cover_data = cover.getvalue()

        class CoverHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path != "/cover.jpg":
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Content-Length", str(len(cover_data)))
                self.end_headers()
                self.wfile.write(cover_data)

        cover_server = ThreadingHTTPServer(("127.0.0.1", 0), CoverHandler)
        inst.addClassCleanup(cover_server.server_close)
        inst.addClassCleanup(cover_server.shutdown)
        threading.Thread(target=cover_server.serve_forever, daemon=True).start()
        my_env["CWT_METADATA_COVER_URL"] = f"http://127.0.0.1:{cover_server.server_port}/cover.jpg"
        command.append("-l")
    if local_ssl:
        ca_cert = os.path.join(base_path, "files", "ca.cert.pem")
        if os.path.isfile(ca_cert):
            my_env.setdefault("SSL_CERT_FILE", ca_cert)
    if env:
        env = {**my_env, **env}
    else:
        env = my_env
    if parameter:
        command.extend(parameter)
    inst.p = process_open(command, [1], sout=None, env=env, cwd=work_path)

    # create a new Firefox session
    options = Options()
    options.add_argument(f"--user-data-dir={app_dir}")
    if os.environ.get('TESTRUN'):
        options.add_argument("--headless")
    inst.driver = webdriver.Firefox(options=options)
    inst.driver.maximize_window()
    wait_for_reboot(host + ":" + port)

    # navigate to the application home page
    inst.driver.get(host + ":" + port)
    WebDriverWait(inst.driver, BOOT_TIME).until(EC.title_contains("Calibre-Web"))

    if inst.p.poll():
        kill_dead_cps(port=port, worker=inst.worker_id, testclass=inst.__name__)
        inst.p = process_open(command, [1], sout=None, env=env, cwd=work_path)
        print('Calibre-Web restarted...')

        wait_for_reboot(host + ":" + port)
        inst.driver.get(host + ":" + port)
        WebDriverWait(inst.driver, BOOT_TIME).until(EC.title_contains("Calibre-Web"))

    if not only_startup:
        # Wait for config screen to show up
        inst.fill_db_config(dict(config_calibre_dir=config['config_calibre_dir']))
        del config['config_calibre_dir']

        # wait for cw to reboot
        wait_for_reboot(host + ":" + port)
        try:
            WebDriverWait(inst.driver, BOOT_TIME).until(EC.presence_of_element_located((By.ID, "flash_success")))
        except Exception:
            pass

        if config:
            inst.fill_basic_config(config)
        wait_for_reboot(host + ":" + port)
        try:
            WebDriverWait(inst.driver, BOOT_TIME).until(EC.presence_of_element_located((By.ID, "flash_success")))
        except Exception:
            pass
        # login
        if not login:
            inst.logout()


def wait_Email_received(func):
    i = 0
    while i < 10:
        time.sleep(2)
        if func():
            return True
        i += 1
    return False


def check_response_language_header(url, header, expected_response, search_text):
    buffer = BytesIO()
    c = pycurl.Curl()
    c.setopt(c.URL, url)
    c.setopt(pycurl.HTTPHEADER, header)
    c.setopt(c.WRITEDATA, buffer)
    c.perform()
    if c.getinfo(c.RESPONSE_CODE) != expected_response:
        return False
    c.close()

    body = buffer.getvalue().decode('utf-8')
    return bool(re.search(search_text, body))


def digest_login(url, expected_response):
    buffer = BytesIO()
    c = pycurl.Curl()
    c.setopt(c.URL, url)
    c.setopt(pycurl.HTTPHEADER,
             ["Authorization: Digest username=\"admin\", "
              "realm=\"calibre\", "
              "nonce=\"40f00b48437860f60066:9bcc076210c0bbc2ebc9278fbba05716bcc55e09daa59f53b9ebe864635cf254\", "
              "uri=\"/config\", algorithm=MD5, response=\"c3d1e34c67fd8b408a167ca61b108a30\", "
              "qop=auth, nc=000000c9, cnonce=\"2a216b9b9c1b1108\""])
    c.setopt(c.WRITEDATA, buffer)
    c.perform()
    if c.getinfo(c.RESPONSE_CODE) != expected_response:
        c.close()
        return False
    c.close()
    return True


def add_hidden_dependency(py_version, names, testclass_name, index="", worker=-1):
    now = datetime.datetime.now().strftime("%H:%M:%S")
    if worker > -1:
        print(f"[Worker {worker}] {now} - {testclass_name} adding dependencies")
    else:
        print(f"[SYSTEM]  {now} - {testclass_name} adding dependencies")
    for name in names:
        with process_open([py_version, "-m", "pip", "install", name], (0, 4)) as r:
            try:
                r.communicate(timeout=600)
                r.wait(2)
            except subprocess.TimeoutExpired:
                r.kill()
            r.communicate()
        environment.add_environment(testclass_name, name)

def add_dependency(py_version, name, testclass_name, worker=-1):
    now = datetime.datetime.now().strftime("%H:%M:%S")
    if worker > -1:
        print(f"[Worker {worker}] {now} - {testclass_name} adding dependencies")
    else:
        print(f"[SYSTEM]  {now} - {testclass_name} adding dependencies")
    element_version = list()
    with open(os.path.join(CALIBRE_WEB_PATH, 'optional-requirements.txt'), 'r') as f:
        requirements = f.readlines()
    for element in name:
        if element.lower().startswith('local|'):
            # full_module_name = ".config_test." + element.split('|')[1]
            # The file gets executed upon import, as expected.
            # tmp = __import__('pkg', fromlist=['mod', 'mod2'])
            whl = importlib.__import__("config_test", fromlist=[element.split('|')[1]])
            element_version.append(whl.__dict__[element.split('|')[1]])
        if element.lower().startswith('limit|'):
            limit = True
            element = element[6:]
        else:
            limit = False

        for line in requirements:
            if element.lower().startswith('git|') \
                    and not line.startswith('#') \
                    and not line == '\n' \
                    and line.lower().startswith('git') \
                    and line.lower().endswith('#egg=' + element.lower().lstrip('git|')+'\n'):
                element_version.append(line.strip('\n'))
            elif not line.startswith('#') \
                    and not line == '\n' \
                    and not line.startswith('git') \
                    and not line.startswith('local') \
                    and line.upper().startswith(element.upper()):
                if not limit:
                    element_version.append(line.split('=', 1)[0].strip('>'))
                else:
                    element_version.append(line.strip())
                break

    for indx, element in enumerate(element_version):
        # python_exe = os.path.join(CALIBRE_WEB_PATH, 'venv', VENV_PYTHON)
        with process_open([py_version, "-m", "pip", "install", element], (0, 4)) as r:
            try:
                r.communicate(timeout=600)
                r.wait(2)
            except subprocess.TimeoutExpired:
                r.kill()
                r.communicate()
        if element.lower().startswith('git'):
            element_version[indx] = element[element.rfind('#egg=')+5:]

    environment.add_environment(testclass_name, element_version)


def remove_dependency(py_version, names):
    # python_exe = os.path.join(CALIBRE_WEB_PATH, 'venv', VENV_PYTHON)
    for name in names:
        if name.startswith('git|'):
            name = name[4:]
        if name.startswith('local|'):
            name = name.split('|')[2]
        if name.startswith('limit|'):
            name = name.split('|')[1]
        with process_open([py_version, "-m", "pip", "uninstall", "-y", name], (0, 5)) as q:
            if os.name == 'nt':
                while q.poll() is None:
                    q.stdout.readline()
            else:
                try:
                    q.communicate(timeout=600)
                    q.wait(2)
                except subprocess.TimeoutExpired:
                    q.kill()
                    q.communicate()


def kill_dead_cps(port, worker=-1, testclass=""):
    killed = False
    for proc in process_iter():
        try:
            for conns in proc.net_connections(kind='inet'):
                if conns.laddr.port == int(port):
                    res = [i for i in proc.cmdline() if 'cps.py' in i]
                    if res:
                        proc.send_signal(SIGKILL)
                        now = datetime.datetime.now().strftime("%H:%M:%S")
                        print(f"[Worker {worker}] {now} - {testclass} Dead Calibre-Web instance killed")
                        print('')
                        killed = True
        except (PermissionError, psutil.AccessDenied, psutil.NoSuchProcess):
            pass
    if killed:
        # Give Calibre-Web time to die
        time.sleep(4)


def unrar_path():
    if sys.platform == "win32":
        unrar_pth = ["C:\\program files\\WinRar\\unrar.exe", "C:\\program files(x86)\\WinRar\\unrar.exe"]
    else:
        unrar_pth = ["/usr/bin/unrar"]
    for element in unrar_pth:
        if os.path.isfile(element):
            return element
    return None


def is_unrar_not_present():
    return unrar_path() is None


def save_logfiles(inst, module_name, index=""):
    result = ""
    if not os.path.isdir(os.path.join(base_path, 'outcome')):
        os.makedirs(os.path.join(base_path, 'outcome'))
    datestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    outdir = os.path.join(base_path, 'outcome', module_name + '-' + datestamp)
    if not os.path.isdir(outdir):
        os.makedirs(outdir)
    for file in ['calibre-web.log', 'calibre-web.log', 'calibre-web.log.1', 'calibre-web.log.2',
                 'access.log', 'access.log.1', 'access.log.2']:
        src = os.path.join(inst.app_dir, file)
        dest = os.path.join(outdir, file)
        if os.path.exists(src):
            with open(src) as fc:
                if "Traceback" in fc.read():
                    result = file
            shutil.move(src, dest)
    inst.assertTrue(result == "", "Exception in File {}".format(result))


def _mail_report_content(result_file):
    def _render_summary_chart(success_count, fail_count, error_count, skip_count):
        width, height = 455, 218
        image = Image.new("RGB", (width, height), "white")
        draw = ImageDraw.Draw(image)

        pie_center_x = 109
        pie_center_y = 109
        pie_radius = 86
        pie_box = (
            pie_center_x - pie_radius,
            pie_center_y - pie_radius,
            pie_center_x + pie_radius,
            pie_center_y + pie_radius,
        )

        parts = [
            ("Pass", max(int(success_count), 0), "#5cb85c"),
            ("Fail", max(int(fail_count), 0), "#d9534f"),
            ("Error", max(int(error_count), 0), "#5bc0de"),
            ("Skip", max(int(skip_count), 0), "#f0ad4e"),
        ]
        total_parts = sum(value for _, value, _ in parts)
        if total_parts == 0:
            draw.ellipse(pie_box, fill="#e0e0e0", outline="#c8c8c8")
        else:
            start_angle = 0.0
            for _, value, color in parts:
                if value == 0:
                    continue
                extent = (value / total_parts) * 360.0
                draw.pieslice(pie_box, start=start_angle, end=start_angle + extent, fill=color, outline="white")
                start_angle += extent

        legend_x = 234
        legend_y = 34
        for label, value, color in parts:
            draw.rectangle((legend_x, legend_y, legend_x + 14, legend_y + 14), fill=color, outline="#999999")
            draw.text((legend_x + 22, legend_y), f"{label}: {value}", fill="#222222")
            legend_y += 39

        output = BytesIO()
        image.save(output, format="PNG")
        return output.getvalue()

    def _format_datetime_for_mail(value):
        if not value:
            return "-"
        if isinstance(value, datetime.datetime):
            dt_value = value
        else:
            dt_value = None
            try:
                dt_value = datetime.datetime.fromisoformat(str(value))
            except ValueError:
                try:
                    time_value = datetime.datetime.strptime(str(value), "%H:%M:%S").time()
                    dt_value = datetime.datetime.combine(datetime.datetime.now().date(), time_value)
                except ValueError:
                    return str(value)
        return dt_value.strftime("%H:%M:%S %d.%m.%Y")

    with open(result_file, "r", encoding="utf-8") as file:
        report_data = json.load(file)

    header = report_data[2] if len(report_data) > 2 and isinstance(report_data[2], dict) else {}
    status = header.get("status", {})
    start_time = _format_datetime_for_mail(header.get("start_time", "-"))
    stop_time = _format_datetime_for_mail(header.get("stop_time", "-"))
    duration = status.get("duration", "-")
    total_duration = status.get("total_duration", "-")
    total = status.get("total", 0)
    success = status.get("success", 0)
    failure = status.get("failure", 0)
    error = status.get("error", 0)
    skip = status.get("skip", 0)

    failed_or_error_tests = []
    for class_result in report_data[4] if len(report_data) > 4 and isinstance(report_data[4], list) else []:
        for test_result in class_result.get("tests", []):
            test_status = test_result.get("status", "")
            if test_status not in ("FAIL", "ERROR"):
                continue
            test_output = test_result.get("script", {}).get("output", "") or "-"
            failed_or_error_tests.append(
                {
                    "status": test_status,
                    "desc": test_result.get("desc", "-"),
                    "output": test_output,
                }
            )

    text_rows = [
        ("Start", start_time),
        ("Stop", stop_time),
        ("Duration", duration),
        ("Total", total),
        ("Success", success),
        ("Failure", failure),
        ("Error", error),
        ("Skip", skip),
    ]
    label_width = max(len(label) for label, _ in text_rows)
    message_text = "\n".join(f"{label.ljust(label_width)} : {value}" for label, value in text_rows) + "\n"
    if failed_or_error_tests:
        message_text += "\nFailed / Error Tests:\n"
        for test_entry in failed_or_error_tests:
            output_line = test_entry["output"].replace("\n", " ")[:220]
            message_text += (
                f"- {test_entry['status']}: {test_entry['desc']}\n"
                f"  Output: {output_line}\n"
            )

    details_html = ""
    if failed_or_error_tests:
        details_rows = []
        for test_entry in failed_or_error_tests:
            row_style = "background:#f8d7da;" if test_entry["status"] == "FAIL" else "background:#dbeafe;"
            details_rows.append(
                f"<tr style='{row_style}'>"
                f"<td style='padding:6px;border:1px solid #000;'>{escape(test_entry['status'])}</td>"
                f"<td style='padding:6px;border:1px solid #000;'>{escape(test_entry['desc'])}</td>"
                f"<td style='padding:6px;border:1px solid #000;white-space:pre-wrap;'>{escape(test_entry['output'][:1200])}</td>"
                "</tr>"
            )
        details_html = (
            "<p style='margin:16px 0 8px;'><strong>Failed / Error Tests</strong></p>"
            "<table style='width:100%;border-collapse:collapse;font-family:Arial,sans-serif;font-size:13px;border:1px solid #000;'>"
            "<tr style='background:#f0f0f0;'>"
            "<th style='text-align:left;padding:6px;border:1px solid #000;'>Type</th>"
            "<th style='text-align:left;padding:6px;border:1px solid #000;'>Test</th>"
            "<th style='text-align:left;padding:6px;border:1px solid #000;'>Output</th>"
            "</tr>"
            + "".join(details_rows)
            + "</table>"
        )

    chart_image = _render_summary_chart(success, failure, error, skip)

    message_html = f"""
    <html>
      <body>
        <p style="text-align:center;margin:0 0 12px;"><img src="cid:summary_chart" width="455" height="218" alt="Test summary chart"></p>
        <table style="border-collapse:collapse;font-family:Arial,sans-serif;font-size:13px;margin:0 0 12px;">
          <tr><td style="padding:4px 10px 4px 0;"><strong>Start</strong></td><td style="padding:4px 0;">{escape(str(start_time))}</td></tr>
          <tr><td style="padding:4px 10px 4px 0;"><strong>Stop</strong></td><td style="padding:4px 0;">{escape(str(stop_time))}</td></tr>
          <tr><td style="padding:4px 10px 4px 0;"><strong>Duration</strong></td><td style="padding:4px 0;">{escape(str(duration))}</td></tr>
        </table>
        <table style="width:100%;border-collapse:collapse;font-family:Arial,sans-serif;font-size:13px;">
          <tr style="background:#f0f0f0;">
            <th style="text-align:center;padding:6px;border:1px solid #dcdcdc;">Total</th>
            <th style="text-align:center;padding:6px;border:1px solid #dcdcdc;">Success</th>
            <th style="text-align:center;padding:6px;border:1px solid #dcdcdc;">Failure</th>
            <th style="text-align:center;padding:6px;border:1px solid #dcdcdc;">Error</th>
            <th style="text-align:center;padding:6px;border:1px solid #dcdcdc;">Skip</th>
          </tr>
          <tr>
            <td style="text-align:center;padding:6px;border:1px solid #dcdcdc;">{total}</td>
            <td style="text-align:center;padding:6px;border:1px solid #dcdcdc;">{success}</td>
            <td style="text-align:center;padding:6px;border:1px solid #dcdcdc;">{failure}</td>
            <td style="text-align:center;padding:6px;border:1px solid #dcdcdc;">{error}</td>
            <td style="text-align:center;padding:6px;border:1px solid #dcdcdc;">{skip}</td>
          </tr>
        </table>
        {details_html}
      </body>
    </html>
    """
    return message_text, message_html, chart_image


def finishing_notifier(result_file):
    try:
        if server_config:
            result_upload(TEST_OS)
    except Exception as e:
        print(e)
    try:
        if email_config:
            message_text, message_html, chart_image = _mail_report_content(result_file)
            msg = MIMEMultipart("related")
            alt_msg = MIMEMultipart("alternative")
            msg['Subject'] = 'Calibre-Web Tests on ' + TEST_OS + ' finished'
            msg['From'] = E_MAIL_ADDRESS
            msg['To'] = E_MAIL_ADDRESS
            alt_msg.attach(MIMEText(message_text, "plain", "utf-8"))
            alt_msg.attach(MIMEText(message_html, "html", "utf-8"))
            msg.attach(alt_msg)
            chart_attachment = MIMEImage(chart_image, _subtype="png")
            chart_attachment.add_header("Content-ID", "<summary_chart>")
            chart_attachment.add_header("Content-Disposition", "inline", filename="summary_chart.png")
            msg.attach(chart_attachment)
            s = smtplib.SMTP(E_MAIL_SERVER_ADDRESS, EMAIL_SERVER_PORT)
            if STARTSSL:
                s.starttls()
            if E_MAIL_LOGIN and E_MAIL_PASSWORD:
                s.login(E_MAIL_LOGIN, E_MAIL_PASSWORD)
            s.send_message(msg)
            s.quit()
    except Exception as e:
        print(e)



def createSSHClient(server, port, user, password):
    client = paramiko.SSHClient()
    client.load_system_host_keys()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(server, int(port), user, password, look_for_keys=False, allow_agent=False)
    return client


def result_upload(test_os):
    ssh = createSSHClient(SERVER_NAME, SERVER_PORT, SERVER_USER, SERVER_PASSWORD)
    ftp_client = ssh.open_sftp()
    file_destination = os.path.normpath(os.path.join(SERVER_FILE_DESTINATION,
                                                     'Calibre-Web TestSummary_' + test_os + '.html')).replace('\\', '/')
    ftp_client.put('./../../calibre-web/test/Calibre-Web TestSummary_' + test_os + '.html', file_destination)
    ftp_client.close()

def result_move(file):
    if move_config:
        shutil.move(file, SERVER_MOVE)


def poweroff(power):
    if power:
        if os.name == 'nt':
            os.system('shutdown /s')
        else:
            os.system('shutdown -P')
        time.sleep(1)


def createcbz(zipname, filenames, finalnames):
    with zipfile.ZipFile(zipname, 'w') as zp:
        for indx, item in enumerate(filenames):
            with open(item, "rb") as f:
                zp.writestr(finalnames[indx], f.read())


def updateZip(zipname_new, zipname_org, filename, data):
    # create a temp copy of the archive without filename
    with zipfile.ZipFile(zipname_org, 'r') as zin:
        with zipfile.ZipFile(zipname_new, 'w') as zout:
            zout.comment = zin.comment  # preserve the comment
            for item in zin.infolist():
                if item.filename != filename:
                    zout.writestr(item, zin.read(item.filename))

    # now add filename with its new data
    with zipfile.ZipFile(zipname_new, mode='a', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(filename, data)


def change_epub_meta(zipname_new=None, zipname_org=DEFAULT_EPUB, meta={}, item={}, guide={}, meta_change={},
                     package_version=None, package_prefix=None):
    with codecs.open(os.path.join(base_path, 'files', 'test.opf'), "r", "utf-8") as f:
        soup = BeautifulSoup(f.read(), "xml")
    for el in soup.find_all("meta"):
        el.prefix = ""
        el.namespace = ""
    soup.find("metadata").prefix = ""
    if package_prefix is not None:
        soup.find("package")["prefix"] = package_prefix
    for k, v in meta.items():
        if k == "author":
            pass
        el = soup.find(k)
        if el is not None:
            el.string = v
        else:
            new_element = soup.new_tag("dc:" + k)
            new_element.string = v
            soup.find("metadata").append(new_element)

    # handle meta_handle block
    for task, to_do in meta_change.items():
        if task in ('create', 'create_identifier', 'create_title', 'create_creator'):
            for attrs in to_do if isinstance(to_do, list) else [to_do]:
                tag = "meta" if task == 'create' else "dc:" + task.removeprefix('create_')
                new_element = soup.new_tag(tag)
                for key, value in attrs.items():
                    if key == "string":
                        new_element.string = value
                    else:
                        new_element[key] = value
                soup.find("metadata").append(new_element)
        elif task == 'delete':
            for key, value in to_do.items():
                soup.find(key).extract()
        if task == 'change':
            for attrs in to_do if isinstance(to_do, list) else [to_do]:
                element = soup.find(attrs['find_title'])
                for key, value in attrs.items():
                    if key == 'find_title':
                        continue
                    if key == "string":
                        element.string = value
                    elif value is None:
                        del element[key]
                    else:
                        element[key] = value

    # handle item block
    for task, to_do in item.items():
        if task == 'change':
            element = soup.find("item", {'id': to_do['find_id']})
            to_do.pop('find_id', None)
            for key, value in to_do.items():
                element[key] = value
        elif task == 'create':
            new_element = soup.new_tag("item")
            for key, value in to_do.items():
                new_element[key] = value
            soup.find("manifest").append(new_element)
        elif task == 'delete':
            for key, value in to_do.items():
                soup.find("item", {key: value}).extract()

    # handle guide block
    for task, to_do in guide.items():
        if task == 'change':
            element = soup.find("reference", {'title': to_do['find_title']})
            to_do.pop('find_title', None)
            for key, value in to_do.items():
                element[key] = value
        elif task == 'create':
            new_element = soup.new_tag("reference")
            for key, value in to_do.items():
                new_element[key] = value
            soup.find("guide").append(new_element)
        elif task == 'delete':
            for key, value in to_do.items():
                soup.find("reference", {key: value}).extract()

    if package_version is not None:
        soup.find("package")["version"] = package_version

    updateZip(zipname_new, zipname_org, 'content.opf', str(soup))


def change_epub_cover(zipname_new, zipname_org, resources, package_path=None):
    """Copy an EPUB, replacing cover resources and optionally moving its package."""
    if os.path.abspath(zipname_new) == os.path.abspath(zipname_org):
        raise ValueError('Source and destination EPUB must differ')
    with zipfile.ZipFile(zipname_org, 'r') as source:
        container = BeautifulSoup(source.read('META-INF/container.xml'), 'xml')
        rootfile = container.find('rootfile')
        original_package = rootfile['full-path']
        destination_package = package_path or original_package
        if destination_package != original_package:
            if destination_package in source.namelist():
                raise ValueError('Destination package already exists in EPUB')
            rootfile['full-path'] = destination_package
        if original_package in resources or destination_package in resources or 'META-INF/container.xml' in resources:
            raise ValueError('Cover resources cannot replace the package or container')
        with zipfile.ZipFile(zipname_new, 'w') as target:
            target.comment = source.comment
            for entry in source.infolist():
                if entry.filename in resources:
                    continue
                data = source.read(entry.filename)
                name = entry.filename
                if name == 'META-INF/container.xml' and destination_package != original_package:
                    data = str(container).encode('utf-8')
                elif name == original_package and destination_package != original_package:
                    name = destination_package
                target.writestr(entry if name == entry.filename else name, data)
            for name, data in resources.items():
                target.writestr(name, data)


def change_comic_meta(zipname_new=None, zipname_org='./files/book1.cbz', element={}):
    with codecs.open(os.path.join(base_path, 'files', 'ComicInfo.xml'), "r", "utf-8") as f:
        soup = BeautifulSoup(f.read(), "xml")
    for k, v in element.items():
        el = soup.find(k)
        el.string = v
    updateZip(zipname_new, zipname_org, 'ComicInfo.xml', str(soup))


def create_2nd_database(new_path):
    try:
        shutil.rmtree(new_path, ignore_errors=True)
        shutil.copytree(os.path.join(base_path, 'Calibre_db'), new_path)
    except FileExistsError:
        print('Test DB already present, might not be a clean version')


def count_files(folder):
    old_total_files = 0
    total_files = 0
    for i in range(0, 10):
        for base, dirs, files in os.walk(folder):
            for _ in files:
                total_files += 1
        if total_files == old_total_files:
            return total_files
        old_total_files = total_files
        total_files = 0
        time.sleep(1)
    return total_files


def read_metadata_epub(content):
    with zipfile.ZipFile(BytesIO(content)) as thezip:
        contentopf = thezip.read("content.opf").decode('utf-8')
    return read_opf_metadata(contentopf)


def read_opf_metadata(file):
    result = {}
    if os.path.isfile(file):
        with codecs.open(file, "r", "utf-8") as f:
            soup = BeautifulSoup(f.read(), "xml")
    elif isinstance(file, str):
        soup = BeautifulSoup(file, "xml")
    result['identifier'] = soup.find_all("identifier")
    cover = soup.find("reference")
    result['cover'] = cover.attrs if cover else ""
    title = soup.find("dc:title")
    result['title'] = title.contents[0] if title else ""
    author = soup.find_all("dc:creator")
    result['author'] = [a.contents[0] for a in author]
    result['author_attr'] = [a.attrs for a in author]
    contributor = soup.find("dc:contributor")
    if contributor:
        result['contributor'] = contributor.contents
        result['contributor_attr'] = contributor.attrs
    else:
        result['contributor'] = ""
        result['contributor_attr'] = ""
    try:
        format_string = "%Y-%m-%dT%H:%M:%S"
        time_string = soup.find("dc:date").contents[0]
        if "." in time_string:
            format_string +=".%f"
        result['pub_date'] = datetime.datetime.strptime(time_string, format_string)
    except ValueError:
        result['pub_date'] = datetime.datetime.strptime(time_string, format_string + "%z")
    except AttributeError:
        result['pub_date'] = ""
    language = soup.find_all("dc:language")
    result['language'] = [lang.contents[0] for lang in language] if language else []
    publisher = soup.find("dc:publisher")
    result['publisher'] = publisher.contents[0] if publisher else ""
    tags = soup.find_all("dc:subject")
    result['tags'] = [t.contents[0] for t in tags] if tags else []
    comment = soup.find("dc:description")
    result['description'] = comment.contents[0] if comment else ""
    series_index = soup.find("meta", {"name": "calibre:series_index"})
    result['series_index'] = series_index.attrs if series_index else ""
    author_link_map = soup.find("meta", {"name": "calibre:author_link_map"})
    result['author_link_map'] = author_link_map.attrs if author_link_map else ""
    series = soup.find("meta", {"name": "calibre:series"})
    result['series'] = series.attrs if series else ""
    rating = soup.find("meta", {"name": "calibre:rating"})
    result['rating'] = rating.attrs if rating else ""
    try:
        format_string = "%Y-%m-%dT%H:%M:%S"
        time_string = soup.find("meta", {"name": "calibre:timestamp"}).attrs['content']
        if "." in time_string:
            format_string +=".%f"
        result['timestamp'] = datetime.datetime.strptime(time_string, format_string)
    except ValueError:
        result['timestamp'] = datetime.datetime.strptime(time_string, format_string + "%z")
    except AttributeError:
        result['timestamp'] = ""
    title_sort = soup.find("meta", {"name": "calibre:title_sort"})
    result['title_sort'] = title_sort.attrs if title_sort else ""
    custom_1 = soup.find("meta", {"name": "calibre:user_metadata:#cust1"})
    result['custom_1'] = custom_1.attrs if custom_1 else ""
    custom_2 = soup.find("meta", {"name": "calibre:user_metadata:#cust2"})
    result['custom_2'] = custom_2.attrs if custom_2 else ""
    custom_3 = soup.find("meta", {"name": "calibre:user_metadata:#cust3"})
    result['custom_3'] = custom_3.attrs if custom_3 else ""
    custom_4 = soup.find("meta", {"name": "calibre:user_metadata:#cust4"})
    result['custom_4'] = custom_4.attrs if custom_4 else ""
    custom_5 = soup.find("meta", {"name": "calibre:user_metadata:#cust5"})
    result['custom_5'] = custom_5.attrs if custom_5 else ""
    custom_6 = soup.find("meta", {"name": "calibre:user_metadata:#cust6"})
    result['custom_6'] = custom_6.attrs if custom_6 else ""
    custom_7 = soup.find("meta", {"name": "calibre:user_metadata:#cust7"})
    result['custom_7'] = custom_7.attrs if custom_7 else ""
    custom_8 = soup.find("meta", {"name": "calibre:user_metadata:#cust8"})
    result['custom_8'] = custom_8.attrs if custom_8 else ""
    custom_9 = soup.find("meta", {"name": "calibre:user_metadata:#cust9"})
    result['custom_9'] = custom_9.attrs if custom_9 else ""
    custom_10 = soup.find("meta", {"name": "calibre:user_metadata:#cust10"})
    result['custom_10'] = custom_10.attrs if custom_10 else ""

    return result