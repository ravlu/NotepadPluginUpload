# Quick Start Guide

## Installation Steps

1. **Install PythonScript 3.x Plugin**
   - Open Notepad++ → Plugins → Plugins Admin
   - Search for "PythonScript" (version 3.x alpha)
   - Install and restart Notepad++

2. **Copy Plugin Scripts**
   - Copy `ConfigureAPI.py` and `UploadXMLToAPI.py` to:
     ```
     %APPDATA%\Notepad++\plugins\config\PythonScript\scripts
     ```
      ```
     C:\Users\rkambham\AppData\Roaming\Notepad++\plugins\Config\PythonScript\scripts
      ```
   - Or add them via: Plugins → Python Script → Configuration → Add

3. **Configure API Settings** (First time only)
   - Run: Plugins → Python Script → ConfigureAPI
   - Enter your API details when prompted

4. **Upload XML Files**
   - Open any XML file in Notepad++
   - Run: Plugins → Python Script → UploadXMLToAPI
   - Confirm upload in the dialog

## Configuration Location

All settings are saved to:
```
C:\Users\rkambham\AppData\Local\Temp\NPPPlugin\config.json
```

## What Gets Sent

The plugin sends a POST request with:
- **Query Params**: `Name` (file name), `SizeKb` (calculated size)
- **Headers**: Authorization, X-Ingr-TenantId, X-Ingr-OrgId, Content-Type
- **Body**: XML content from the current file

## Testing

Use the included `test-sample.xml` to verify the setup works correctly.

For detailed documentation, see [README.md](README.md).
