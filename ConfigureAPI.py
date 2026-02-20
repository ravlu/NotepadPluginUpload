"""
Notepad++ PythonScript Plugin - API Configuration
Reads API settings from config.json in the current folder and saves to NPPPlugin config location
"""

import os
import json

# Source config file (in the same folder as this script)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCE_CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")

# Destination config file (where UploadXMLToAPI.py reads from)
CONFIG_DIR = r"C:\Users\rkambham\AppData\Local\Temp\NPPPlugin"
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")

# Required fields in config.json
REQUIRED_FIELDS = ["api_endpoint", "auth_token", "tenant_id", "org_id"]

def load_source_config():
    """Load configuration from source config.json in script folder"""
    if not os.path.exists(SOURCE_CONFIG_FILE):
        notepad.messageBox(
            "config.json not found in script folder!\n\n"
            "Please create a config.json file at:\n{0}\n\n"
            "Required fields:\n"
            "- api_endpoint\n"
            "- auth_token\n"
            "- tenant_id\n"
            "- org_id\n"
            "- file_name_override (optional)".format(SOURCE_CONFIG_FILE),
            "Configuration File Missing"
        )
        return None
    
    try:
        with open(SOURCE_CONFIG_FILE, 'r') as f:
            return json.load(f)
    except Exception as e:
        notepad.messageBox(
            "Error reading config.json:\n{0}".format(str(e)),
            "Configuration Error"
        )
        return None

def validate_config(config):
    """Validate that all required fields are present"""
    missing_fields = []
    for field in REQUIRED_FIELDS:
        if field not in config or not config[field]:
            missing_fields.append(field)
    
    if missing_fields:
        notepad.messageBox(
            "Missing required fields in config.json:\n\n{0}\n\n"
            "Please add these fields to your config.json file.".format("\n".join(missing_fields)),
            "Configuration Incomplete"
        )
        return False
    
    return True

def save_config(config):
    """Save configuration to NPPPlugin config location"""
    try:
        # Create directory if it doesn't exist
        if not os.path.exists(CONFIG_DIR):
            os.makedirs(CONFIG_DIR)
        
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=2)
        
        return True
    except Exception as e:
        notepad.messageBox(
            "Error saving config: {0}".format(str(e)),
            "Configuration Error"
        )
        return False

def configure():
    """Main configuration function - reads from local config.json and saves to NPPPlugin location"""
    # Load config from source file
    config = load_source_config()
    if not config:
        return
    
    # Validate required fields
    if not validate_config(config):
        return
    
    # Build config object (strip whitespace from values)
    new_config = {
        "api_endpoint": config["api_endpoint"].strip(),
        "auth_token": config["auth_token"].strip(),
        "tenant_id": config["tenant_id"].strip(),
        "org_id": config["org_id"].strip(),
        "file_name_override": config.get("file_name_override", "").strip()
    }
    
    # Save configuration
    if save_config(new_config):
        notepad.messageBox(
            "Configuration loaded and saved successfully!\n\n"
            "Source: {0}\n"
            "Destination: {1}\n\n"
            "API Endpoint: {2}\n"
            "Tenant ID: {3}\n"
            "Org ID: {4}\n"
            "Auth Token: {5}...".format(
                SOURCE_CONFIG_FILE,
                CONFIG_FILE,
                new_config["api_endpoint"],
                new_config["tenant_id"],
                new_config["org_id"],
                new_config["auth_token"][:30] if len(new_config["auth_token"]) > 30 else new_config["auth_token"]
            ),
            "Configuration Saved"
        )
    else:
        notepad.messageBox("Failed to save configuration.", "Error")

# Run configuration
if __name__ == "__main__":
    configure()
else:
    configure()
