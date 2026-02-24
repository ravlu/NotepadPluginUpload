"""
Notepad++ PythonScript Plugin - Upload XML to API
Upload current XML file to REST API endpoint with authentication
Reads configuration from config.json in the script folder
"""

import os
import json
import math
try:
    # Python 3
    from urllib.request import Request, urlopen
    from urllib.error import URLError, HTTPError
    from urllib.parse import urlencode, quote
except ImportError:
    # Python 2 fallback
    from urllib2 import Request, urlopen, URLError, HTTPError
    from urllib import urlencode, quote

# Configuration file path (in the same folder as this script)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")
#TOKEN_FILE = os.path.join(SCRIPT_DIR, "token.txt")
TOKEN_FILE = "D:\\token.txt"

# Required fields in config.json (auth_token is now read from token.txt)
REQUIRED_FIELDS = ["api_endpoint", "tenant_id", "org_id"]

def log(message):
    """Print debug message to console"""
    print("[UploadXML] {0}".format(message))

def load_config():
    """Load configuration from config.json in script folder"""
    log("Loading config from: {0}".format(CONFIG_FILE))
    
    if not os.path.exists(CONFIG_FILE):
        log("ERROR: Config file not found!")
        notepad.messageBox(
            "config.json not found in script folder!\n\n"
            "Please create a config.json file at:\n{0}\n\n"
            "Required fields:\n"
            "- api_endpoint\n"
            "- auth_token\n"
            "- tenant_id\n"
            "- org_id".format(CONFIG_FILE),
            "Configuration Missing"
        )
        return None
    
    try:
        with open(CONFIG_FILE, 'r') as f:
            config = json.load(f)
            log("Config loaded successfully")
            return config
    except Exception as e:
        log("ERROR loading config: {0}".format(str(e)))
        notepad.messageBox(
            "Error loading configuration:\n{0}".format(str(e)),
            "Configuration Error"
        )
        return None

def load_token():
    """Load authentication token from token.txt file"""
    log("Loading token from: {0}".format(TOKEN_FILE))
    
    if not os.path.exists(TOKEN_FILE):
        log("ERROR: Token file not found!")
        notepad.messageBox(
            "token.txt not found in script folder!\n\n"
            "Please create a token.txt file at:\n{0}\n\n"
            "The file should contain your authentication token.\n"
            "You can include or omit the 'Bearer ' prefix.".format(TOKEN_FILE),
            "Token File Missing"
        )
        return None
    
    try:
        with open(TOKEN_FILE, 'r') as f:
            token = f.read()
        
        # Trim whitespace and newlines
        token = token.strip()
        
        if not token:
            log("ERROR: Token file is empty!")
            notepad.messageBox(
                "token.txt is empty!\n\n"
                "Please add your authentication token to the file.",
                "Token File Empty"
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
        notepad.messageBox(
            "Error loading token:\n{0}".format(str(e)),
            "Token Load Error"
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
        notepad.messageBox(
            "Missing required fields in config.json:\n\n{0}\n\n"
            "Please add these fields to your config.json file.".format("\n".join(missing_fields)),
            "Configuration Incomplete"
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
        notepad.messageBox(
            "Error reading file content:\n{0}".format(str(e)),
            "File Read Error"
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
        notepad.messageBox(
            "Error getting file name:\n{0}".format(str(e)),
            "File Name Error"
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
        notepad.messageBox(
            "Error calculating file size:\n{0}".format(str(e)),
            "Size Calculation Error"
        )
        return 0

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
                            error_msg += "\n  {0}".format(error_detail[:200])
                        error_messages.append(error_msg)
        except Exception as parse_error:
            log("Warning: Could not parse response JSON: {0}".format(str(parse_error)))
        
        if has_errors:
            # Show failure message with errors
            errors_text = "\n".join(error_messages[:5])  # Limit to first 5 errors
            if len(error_messages) > 5:
                errors_text += "\n... and {0} more errors".format(len(error_messages) - 5)
            
            notepad.messageBox(
                "Upload Failed!\n\n"
                "File: {0}\n"
                "Size: {1} KB\n"
                "Response Code: {2}\n\n"
                "Errors:\n{3}".format(upload_file_name, size_kb, response_code, errors_text),
                "Upload Failed"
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
        log("Error Body: {0}".format(error_body[:500]))
        log("URL: {0}".format(url))
        log("Tenant ID: {0}".format(tenant_id))
        log("Org ID: {0}".format(org_id))
        log("Auth Token (first 50 chars): {0}".format(auth_token[:50] if len(auth_token) > 50 else auth_token))
        log("=============================")
        
        # Show debug info for auth errors
        debug_info = ""
        if e.code == 401 or e.code == 403:
            debug_info = (
                "\n\n--- Debug Info ---\n"
                "URL: {0}\n"
                "Tenant ID: {1}\n"
                "Org ID: {2}\n"
                "Auth Token (first 30 chars): {3}..."
            ).format(url, tenant_id, org_id, auth_token[:30] if len(auth_token) > 30 else auth_token)
        notepad.messageBox(
            "HTTP Error {0}:\n{1}\n\n"
            "Response:\n{2}{3}".format(e.code, e.reason, error_body[:400], debug_info),
            "Upload Failed"
        )
        return False
        
    except URLError as e:
        log("URL Error: {0}".format(str(e.reason)))
        notepad.messageBox(
            "URL Error:\n{0}".format(str(e.reason)),
            "Upload Failed"
        )
        return False
        
    except Exception as e:
        log("Unexpected error: {0}".format(str(e)))
        notepad.messageBox(
            "Unexpected error during upload:\n{0}".format(str(e)),
            "Upload Failed"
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
        return
    
    # Add token to config for upload function
    config["auth_token"] = auth_token
    
    # Get current file content
    xml_content = get_current_file_content()
    if not xml_content:
        return
    
    # Check if content is empty
    if not xml_content.strip():
        log("ERROR: File is empty")
        notepad.messageBox(
            "The current file is empty!\n\n"
            "Please open an XML file with content before uploading.",
            "Empty File"
        )
        return
    
    # Get current file name
    file_name = get_current_file_name()
    
    # Calculate file size
    size_kb = calculate_size_kb(xml_content)
    
    # Upload directly without confirmation
    log("Starting upload...")
    upload_xml(config, file_name, xml_content, size_kb)

# Run main function
if __name__ == "__main__":
    main()
else:
    main()
