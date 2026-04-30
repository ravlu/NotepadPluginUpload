"""
Notepad++ PythonScript Plugin - Upload XML to API
Upload current XML file to REST API endpoint with authentication
Reads configuration from config.json in the script folder
"""

import os
import json
import math
import hashlib
import base64
import webbrowser
import ctypes
import subprocess
from datetime import datetime
import traceback
try:
    # Python 3
    from urllib.request import Request, urlopen
    from urllib.error import URLError, HTTPError
    from urllib.parse import urlencode, quote, urlparse, parse_qs
except ImportError:
    # Python 2 fallback
    from urllib2 import Request, urlopen, URLError, HTTPError
    from urllib import urlencode, quote
    from urlparse import urlparse, parse_qs

# Configuration file path (in the same folder as this script)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")
ERROR_LOG_FILE = os.path.join(SCRIPT_DIR, "UploadXML_error_log.txt")
#TOKEN_FILE = os.path.join(SCRIPT_DIR, "token.txt")
TOKEN_FILE = "D:\\token.txt"

# Required fields in config.json (auth_token is now read from token.txt)
REQUIRED_FIELDS = ["api_endpoint", "tenant_id", "org_id"]

# OAuth 2.0 Configuration (Authorization Code + PKCE)
OAUTH_AUTH_URL = "https://sandbox.intergraphsmartcloud.com/oauth2/aus49bm98pVnWAl0P0x7/v1/authorize"
OAUTH_TOKEN_URL = "https://sandbox.intergraphsmartcloud.com/oauth2/aus49bm98pVnWAl0P0x7/v1/token"
OAUTH_CLIENT_ID = "0oa49bn6b9JJzIFu40x7"
OAUTH_SCOPE = "ingr.api"
OAUTH_AUDIENCE = "5377fd8c-2461-40fa-bda2-f733d693601"
OAUTH_REDIRECT_URI = "https://preview.powerbi.com/views/oauthredirect.html"

def log(message):
    """Print debug message to console"""
    print("[UploadXML] {0}".format(message))

def report_error(title, details):
    """Write errors to a text log file and open it in Notepad++."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = (
        "=" * 80 + "\n"
        "Time: {0}\n"
        "Title: {1}\n\n"
        "{2}\n"
    ).format(timestamp, title, details)

    try:
        with open(ERROR_LOG_FILE, 'w') as log_file:
            log_file.write(log_entry)
        log("Error written to log file: {0}".format(ERROR_LOG_FILE))
    except Exception as e:
        log("ERROR writing log file: {0}".format(str(e)))
        return

    try:
        subprocess.Popen(["notepad++", ERROR_LOG_FILE])
    except Exception as e:
        log("Could not open Notepad++: {0}".format(str(e)))

def pretty_json_or_text(text):
    """Return pretty JSON string when possible; otherwise return original text."""
    try:
        parsed = json.loads(text)
        return json.dumps(parsed, indent=2)
    except Exception:
        return text

def load_config():
    """Load configuration from config.json in script folder"""
    log("Loading config from: {0}".format(CONFIG_FILE))
    
    if not os.path.exists(CONFIG_FILE):
        log("ERROR: Config file not found!")
        report_error(
            "Configuration Missing",
            "config.json not found in script folder!\n\n"
            "Please create a config.json file at:\n{0}\n\n"
            "Required fields:\n"
            "- api_endpoint\n"
            "- auth_token\n"
            "- tenant_id\n"
            "- org_id".format(CONFIG_FILE),
        )
        return None
    
    try:
        with open(CONFIG_FILE, 'r') as f:
            config = json.load(f)
            log("Config loaded successfully")
            return config
    except Exception as e:
        log("ERROR loading config: {0}".format(str(e)))
        report_error(
            "Configuration Error"
            ,"Error loading configuration:\n{0}".format(str(e))
        )
        return None

def load_token():
    """Load authentication token from token.txt file"""
    log("Loading token from: {0}".format(TOKEN_FILE))
    
    if not os.path.exists(TOKEN_FILE):
        log("ERROR: Token file not found!")
        report_error(
            "Token File Missing",
            "token.txt not found in script folder!\n\n"
            "Please create a token.txt file at:\n{0}\n\n"
            "The file should contain your authentication token.\n"
            "You can include or omit the 'Bearer ' prefix.".format(TOKEN_FILE),
        )
        return None
    
    try:
        with open(TOKEN_FILE, 'r') as f:
            token = f.read()
        
        # Trim whitespace and newlines
        token = token.strip()
        
        if not token:
            log("ERROR: Token file is empty!")
            report_error(
                "Token File Empty",
                "token.txt is empty!\n\n"
                "Please add your authentication token to the file.",
            )
            return None
        
        # Ensure Bearer prefix is present (case-insensitive check)
        if not token.lower().startswith("bearer "):
            token = "Bearer " + token
            log("Added 'Bearer ' prefix to token")
        
        log("Token loaded successfully (length: {0} chars)".format(len(token)))
        return token
        
    except Exception as e:
        log("ERROR loading token: {0}".format(str(e)))
        report_error(
            "Token Load Error"
            ,"Error loading token:\n{0}".format(str(e))
        )
        return None

def validate_config(config):
    """Validate that all required fields are present"""
    missing_fields = []
    for field in REQUIRED_FIELDS:
        if field not in config or not config[field]:
            missing_fields.append(field)
    
    if missing_fields:
        log("ERROR: Missing required fields: {0}".format(", ".join(missing_fields)))
        report_error(
            "Configuration Incomplete",
            "Missing required fields in config.json:\n\n{0}\n\n"
            "Please add these fields to your config.json file.".format("\n".join(missing_fields)),
        )
        return False
    
    return True

def get_current_file_content():
    """Get the current file content from Notepad++"""
    try:
        content = editor.getText()
        log("File content loaded, length: {0} chars".format(len(content)))
        return content
    except Exception as e:
        log("ERROR reading file content: {0}".format(str(e)))
        report_error(
            "File Read Error"
            ,"Error reading file content:\n{0}".format(str(e))
        )
        return None

def get_current_file_name():
    """Get the current file name"""
    try:
        file_path = notepad.getCurrentFilename()
        file_name = os.path.basename(file_path)
        log("Current file: {0}".format(file_name))
        return file_name
    except Exception as e:
        log("ERROR getting file name: {0}".format(str(e)))
        report_error(
            "File Name Error"
            ,"Error getting file name:\n{0}".format(str(e))
        )
        return "unknown.xml"

def calculate_size_kb(content):
    """Calculate size of content in KB (rounded up)"""
    try:
        byte_size = len(content.encode('utf-8'))
        size_kb = int(math.ceil(byte_size / 1024.0))
        log("File size: {0} bytes ({1} KB)".format(byte_size, size_kb))
        return size_kb
    except Exception as e:
        log("ERROR calculating file size: {0}".format(str(e)))
        report_error(
            "Size Calculation Error"
            ,"Error calculating file size:\n{0}".format(str(e))
        )
        return 0

def generate_pkce_pair():
    """Generate PKCE code_verifier and code_challenge for OAuth"""
    code_verifier_bytes = os.urandom(32)
    code_verifier = base64.urlsafe_b64encode(code_verifier_bytes).rstrip(b'=').decode('ascii')
    challenge_digest = hashlib.sha256(code_verifier.encode('ascii')).digest()
    code_challenge = base64.urlsafe_b64encode(challenge_digest).rstrip(b'=').decode('ascii')
    return code_verifier, code_challenge

def get_clipboard_text():
    """Read text from Windows clipboard using ctypes"""
    CF_UNICODETEXT = 13
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32

    # Set proper argument and return types for 64-bit compatibility
    user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    user32.OpenClipboard.restype = ctypes.c_bool
    user32.GetClipboardData.argtypes = [ctypes.c_uint]
    user32.GetClipboardData.restype = ctypes.c_void_p
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = ctypes.c_bool
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock.restype = ctypes.c_bool

    if not user32.OpenClipboard(None):
        return None
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return None
        locked = kernel32.GlobalLock(handle)
        if not locked:
            return None
        try:
            return ctypes.wstring_at(locked)
        finally:
            kernel32.GlobalUnlock(locked)
    finally:
        user32.CloseClipboard()

def exchange_code_for_token(auth_code, code_verifier):
    """Exchange authorization code for access token via token endpoint"""
    token_data = urlencode({
        'grant_type': 'authorization_code',
        'client_id': OAUTH_CLIENT_ID,
        'code': auth_code,
        'redirect_uri': OAUTH_REDIRECT_URI,
        'code_verifier': code_verifier,
        'audience': OAUTH_AUDIENCE
    }).encode('utf-8')

    headers = {
        'Content-Type': 'application/x-www-form-urlencoded'
    }

    request = Request(OAUTH_TOKEN_URL, data=token_data, headers=headers)

    try:
        response = urlopen(request)
        response_json = json.loads(response.read().decode('utf-8'))
        access_token = response_json.get('access_token')

        if access_token:
            log("Token obtained successfully (length: {0})".format(len(access_token)))
            return access_token
        else:
            log("No access_token in response: {0}".format(json.dumps(response_json)))
            return None
    except HTTPError as e:
        error_body = e.read().decode('utf-8') if hasattr(e, 'read') else 'No error body'
        log("Token exchange failed: HTTP {0} - {1}".format(e.code, error_body))
        return None
    except Exception as e:
        log("Token exchange error: {0}".format(str(e)))
        return None

def open_login_popup(auth_url):
    """Open a login popup window using PowerShell WebBrowser control.
    Automatically captures the redirect URL when login completes.
    Returns the redirect URL with auth code, or None if failed/cancelled."""
    temp_dir = os.environ.get('TEMP', os.path.join(os.path.expanduser('~'), 'AppData', 'Local', 'Temp'))
    ps_script_path = os.path.join(temp_dir, 'npp_oauth_login.ps1')
    output_file = os.path.join(temp_dir, 'npp_oauth_result.txt')

    ps_script = """
param([string]$AuthUrl, [string]$OutputFile)

[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# Set IE11 rendering mode for this process
$exeName = [System.IO.Path]::GetFileName([System.Diagnostics.Process]::GetCurrentProcess().MainModule.FileName)
$regPath = "HKCU:\\Software\\Microsoft\\Internet Explorer\\Main\\FeatureControl\\FEATURE_BROWSER_EMULATION"
if (-not (Test-Path $regPath)) { New-Item -Path $regPath -Force | Out-Null }
Set-ItemProperty -Path $regPath -Name $exeName -Value 11001 -Type DWord

Add-Type -AssemblyName System.Windows.Forms
[System.Windows.Forms.Application]::EnableVisualStyles()

$script:resultUrl = ""

$form = New-Object System.Windows.Forms.Form
$form.Text = "HexagonPPM - Sandbox - Sign In"
$form.Width = 900
$form.Height = 750
$form.StartPosition = "CenterScreen"

$web = New-Object System.Windows.Forms.WebBrowser
$web.Dock = [System.Windows.Forms.DockStyle]::Fill
$web.ScriptErrorsSuppressed = $true

$web.add_Navigated({
    $url = $web.Url.ToString()
    if ($url.StartsWith("https://preview.powerbi.com/views/oauthredirect.html")) {
        $script:resultUrl = $url
        $form.Close()
    }
})

$form.Controls.Add($web)
$web.Navigate($AuthUrl)
[void]$form.ShowDialog()

if ($script:resultUrl -ne "") {
    [System.IO.File]::WriteAllText($OutputFile, $script:resultUrl)
}
"""

    try:
        with open(ps_script_path, 'w') as f:
            f.write(ps_script)

        # Remove old output file if exists
        if os.path.exists(output_file):
            os.remove(output_file)

        log("Launching login popup...")
        proc = subprocess.Popen(
            ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass',
             '-File', ps_script_path, auth_url, output_file],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        proc.wait()
        log("Login popup closed (exit code: {0})".format(proc.returncode))

        # Read captured redirect URL
        if os.path.exists(output_file):
            with open(output_file, 'r') as f:
                redirect_url = f.read().strip()
            os.remove(output_file)
            if redirect_url:
                log("Popup captured redirect URL: {0}".format(redirect_url[:100]))
                return redirect_url

        log("No redirect URL captured from popup")
        return None

    except Exception as e:
        log("Login popup error: {0}".format(str(e)))
        return None
    finally:
        try:
            os.remove(ps_script_path)
        except:
            pass

def perform_oauth_login():
    """Perform OAuth Authorization Code + PKCE login flow.
    Uses an embedded browser popup to handle login automatically.
    Falls back to external browser + clipboard if popup fails."""

    # Generate PKCE pair
    code_verifier, code_challenge = generate_pkce_pair()
    log("PKCE pair generated")

    # Build authorization URL
    auth_params = urlencode({
        'client_id': OAUTH_CLIENT_ID,
        'response_type': 'code',
        'scope': OAUTH_SCOPE,
        'redirect_uri': OAUTH_REDIRECT_URI,
        'state': '5377fd8c-2461-40fa-bda2-f733d6936019',
        'code_challenge': code_challenge,
        'code_challenge_method': 'S256',
        'audience': OAUTH_AUDIENCE
    })
    auth_url = "{0}?{1}".format(OAUTH_AUTH_URL, auth_params)
    log("Auth URL: {0}".format(auth_url))

    # Try embedded browser popup first
    redirect_url = open_login_popup(auth_url)

    # Fallback to external browser + clipboard if popup failed
    if not redirect_url:
        log("Popup failed, falling back to browser + clipboard")
        webbrowser.open(auth_url)
        notepad.messageBox(
            "A browser window has been opened for login.\n\n"
            "After completing the login:\n"
            "1. Copy the full URL from your browser address bar\n"
            "2. Then click OK\n\n"
            "The authorization code will be read from your clipboard.",
            "Complete Login"
        )
        redirect_url = get_clipboard_text()
        if redirect_url:
            redirect_url = redirect_url.strip()

    if not redirect_url:
        report_error("Login Cancelled", "Login was cancelled or no URL was captured.")
        return None

    # Parse code from redirect URL (check both query params and fragment)
    parsed = urlparse(redirect_url)
    params = parse_qs(parsed.query)
    auth_code = params.get('code', [None])[0]

    if not auth_code and parsed.fragment:
        fragment_params = parse_qs(parsed.fragment)
        auth_code = fragment_params.get('code', [None])[0]

    if not auth_code:
        report_error(
            "Authorization Failed",
            "Could not find authorization code.\n\n"
            "URL: {0}".format(redirect_url[:300]),
        )
        return None

    log("Authorization code extracted, exchanging for token...")
    token = exchange_code_for_token(auth_code, code_verifier)

    if token:
        try:
            with open(TOKEN_FILE, 'w') as f:
                f.write(token)
            log("Token saved to {0}".format(TOKEN_FILE))
            notepad.messageBox(
                "Login successful!\n\n"
                "Token has been saved to:\n{0}\n\n"
                "The upload will now be retried.".format(TOKEN_FILE),
                "Login Success"
            )
            return token
        except Exception as e:
            log("Error saving token: {0}".format(str(e)))
            report_error(
                "Token Save Error"
                ,"Token obtained but could not be saved:\n{0}".format(str(e))
            )
            return None
    else:
        report_error(
            "Token Exchange Failed",
            "Failed to exchange authorization code for access token.\n\n"
            "Check the Notepad++ console for details."
        )
        return None

def upload_xml(config, file_name, xml_content, size_kb):
    """Upload XML content to API endpoint"""
    try:
        # Use file name override if specified, otherwise use current file name
        upload_file_name = config.get("file_name_override", "").strip() or file_name
        
        # URL-encode the filename (spaces become %20, etc.) but keep single quotes unencoded
        encoded_file_name = quote(upload_file_name, safe="")
        
        # Build query string - single quotes around the filename as expected by the API
        query_string = "Name='{0}'&SizeKb={1}".format(encoded_file_name, size_kb)
        
        # Build complete URL with query parameters
        api_url = config["api_endpoint"].strip()
        if '?' in api_url:
            url = "{0}&{1}".format(api_url, query_string)
        else:
            url = "{0}?{1}".format(api_url, query_string)
        
        # Prepare headers - strip whitespace from config values
        auth_token = config["auth_token"].strip()
        tenant_id = config["tenant_id"].strip()
        org_id = config["org_id"].strip()
        
        headers = {
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'X-Ingr-TenantId': tenant_id,
            'X-Ingr-OrgId': org_id,
            'Content-Type': 'application/xml',
            'Authorization': auth_token
        }
        
        # Debug output to console
        log("=== REQUEST DEBUG INFO ===")
        log("URL: {0}".format(url))
        log("Method: POST")
        log("Headers:")
        log("  Accept: {0}".format(headers['Accept']))
        log("  X-Ingr-TenantId: {0}".format(tenant_id))
        log("  X-Ingr-OrgId: {0}".format(org_id))
        log("  Content-Type: {0}".format(headers['Content-Type']))
        log("  Authorization: {0}...".format(auth_token[:50] if len(auth_token) > 50 else auth_token))
        log("Body size: {0} bytes".format(len(xml_content.encode('utf-8'))))
        log("==========================")
        
        # Encode content as bytes
        data = xml_content.encode('utf-8')
        
        # Create request
        request = Request(url, data=data, headers=headers)
        
        log("Sending request...")
        
        # Send request
        response = urlopen(request)
        
        # Read response
        response_data = response.read().decode('utf-8')
        response_code = response.getcode()
        
        log("=== RESPONSE DEBUG INFO ===")
        log("Response Code: {0}".format(response_code))
        log("Response Body: {0}".format(response_data))
        log("===========================")
        
        # Parse response JSON and check for errors
        has_errors = False
        error_messages = []
        
        try:
            response_json = json.loads(response_data)
            containers = response_json.get("Containers", [])
            
            for container in containers:
                errors = container.get("Errors", [])
                if errors:
                    has_errors = True
                    for error in errors:
                        error_title = error.get("Title", "Unknown error")
                        error_detail = error.get("Detail", "")
                        error_uid = error.get("UID", "")
                        
                        # Log error to console
                        log("=== IMPORT ERROR ===")
                        log("Title: {0}".format(error_title))
                        log("Detail: {0}".format(error_detail))
                        log("UID: {0}".format(error_uid))
                        log("====================")
                        
                        # Build error message for dialog
                        error_msg = "- {0}".format(error_title)
                        if error_detail:
                            error_msg += "\n  {0}".format(error_detail)
                        if error_uid:
                            error_msg += "\n  UID: {0}".format(error_uid)
                        error_messages.append(error_msg)
        except Exception as parse_error:
            log("Warning: Could not parse response JSON: {0}".format(str(parse_error)))
        
        if has_errors:
            # Keep full API error details for troubleshooting.
            errors_text = "\n\n".join(error_messages)
            
            report_error(
                "Upload Failed",
                "Upload Failed!\n\n"
                "File: {0}\n"
                "Size: {1} KB\n"
                "Response Code: {2}\n\n"
                "Errors:\n{3}\n\n"
                "Full API Response:\n{4}".format(
                    upload_file_name,
                    size_kb,
                    response_code,
                    errors_text,
                    pretty_json_or_text(response_data)
                ),
            )
            return False
        else:
            # Show success message
            notepad.messageBox(
                "Upload Successful!\n\n"
                "File: {0}\n"
                "Size: {1} KB\n"
                "Response Code: {2}\n\n"
                "Response:\n{3}".format(upload_file_name, size_kb, response_code, response_data[:500]),
                "Upload Success"
            )
            return True
        
    except HTTPError as e:
        error_body = e.read().decode('utf-8') if hasattr(e, 'read') else 'No error body'
        
        log("=== HTTP ERROR DEBUG INFO ===")
        log("HTTP Error Code: {0}".format(e.code))
        log("HTTP Error Reason: {0}".format(e.reason))
        log("Error Body: {0}".format(error_body))
        log("URL: {0}".format(url))
        log("Tenant ID: {0}".format(tenant_id))
        log("Org ID: {0}".format(org_id))
        log("Auth Token (first 50 chars): {0}".format(auth_token[:50] if len(auth_token) > 50 else auth_token))
        log("=============================")
        
        # Show debug info for auth errors
        debug_info = ""
        if e.code == 401 or e.code == 403:
            log("Authorization error detected (HTTP {0}), will trigger OAuth login".format(e.code))
            return "AUTH_ERROR"
        report_error(
            "Upload Failed",
            "HTTP Error {0}:\n{1}\n\n"
            "Response:\n{2}{3}".format(
                e.code,
                e.reason,
                pretty_json_or_text(error_body),
                debug_info
            ),
        )
        return False
        
    except URLError as e:
        log("URL Error: {0}".format(str(e.reason)))
        report_error(
            "Upload Failed"
            ,"URL Error:\n{0}".format(str(e.reason))
        )
        return False
        
    except Exception as e:
        log("Unexpected error: {0}".format(str(e)))
        report_error(
            "Upload Failed"
            ,"Unexpected error during upload:\n{0}\n\nTraceback:\n{1}".format(str(e), traceback.format_exc())
        )
        return False

def main():
    """Main upload function"""
    log("=== Starting XML Upload ===")
    
    # Load configuration
    config = load_config()
    if not config:
        return
    
    # Validate config
    if not validate_config(config):
        return
    
    # Load token from token.txt
    auth_token = load_token()
    if not auth_token:
        # No token file - try OAuth login directly
        log("No token available, initiating OAuth login...")
        notepad.messageBox(
            "No authentication token found.\n\n"
            "Click OK to open the browser for login.",
            "Authorization Required"
        )
        new_token = perform_oauth_login()
        if not new_token:
            return
        auth_token = "Bearer " + new_token if not new_token.lower().startswith("bearer ") else new_token

    # Add token to config for upload function
    config["auth_token"] = auth_token

    # Get current file content
    xml_content = get_current_file_content()
    if not xml_content:
        return

    # Check if content is empty
    if not xml_content.strip():
        log("ERROR: File is empty")
        report_error(
            "Empty File",
            "The current file is empty!\n\n"
            "Please open an XML file with content before uploading."
        )
        return

    # Get current file name
    file_name = get_current_file_name()

    # Calculate file size
    size_kb = calculate_size_kb(xml_content)

    # Upload directly without confirmation
    log("Starting upload...")
    result = upload_xml(config, file_name, xml_content, size_kb)

    # If authorization failed, trigger OAuth login and retry
    if result == "AUTH_ERROR":
        log("Authorization failed, initiating OAuth login...")
        notepad.messageBox(
            "Authorization failed (token expired or invalid).\n\n"
            "Click OK to open the browser for login.",
            "Authorization Required"
        )
        new_token = perform_oauth_login()
        if new_token:
            auth_token = "Bearer " + new_token if not new_token.lower().startswith("bearer ") else new_token
            config["auth_token"] = auth_token
            log("Retrying upload with new token...")
            upload_xml(config, file_name, xml_content, size_kb)

# Run main function
if __name__ == "__main__":
    main()
else:
    main()
