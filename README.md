# Notepad++ XML Upload Plugin

Upload XML files from Notepad++ directly to your REST API endpoint with authentication and automatic file size calculation.

## Prerequisites

- **Notepad++** installed
- **PythonScript 3.x plugin** for Notepad++ (supports Python 3)

## Installation

### Step 1: Install PythonScript Plugin

1. Open Notepad++
2. Go to **Plugins** → **Plugins Admin...**
3. Search for **"PythonScript"**
4. Install **PythonScript 3.x** (alpha version with Python 3 support)
5. Restart Notepad++ if prompted

### Step 2: Install the Plugin Scripts

1. Download or copy these two files to your PythonScript scripts directory:
   - `ConfigureAPI.py`
   - `UploadXMLToAPI.py`

2. Default PythonScript scripts location:
   ```
   C:\Users\<YourUsername>\AppData\Roaming\Notepad++\plugins\config\PythonScript\scripts
   ```

3. Alternatively, you can place them in any directory and add them via:
   - **Plugins** → **Python Script** → **Configuration** → **Add** script

### Step 3: Add Scripts to Notepad++ Menu (Optional)

For quick access, add the scripts to the Notepad++ menu:

1. Go to **Plugins** → **Python Script** → **Configuration**
2. Under **Menu items**, add:
   - `ConfigureAPI.py`
   - `UploadXMLToAPI.py`
3. Click **OK**

Now you can access them via **Plugins** → **Python Script** menu.

## Configuration

### First Time Setup

Before uploading any files, you must configure the API settings:

1. In Notepad++, run: **Plugins** → **Python Script** → **ConfigureAPI**
2. Enter the following information when prompted:
   - **API Endpoint URL**: Your API endpoint (e.g., `http://localhost:810/api/v2/SDA/ImportData`)
   - **Authorization Token**: Your authentication token
   - **X-Ingr-TenantId**: Tenant ID header value (e.g., `1`)
   - **X-Ingr-OrgId**: Organization ID header value (e.g., `5377fd8c-2461-40fa-bda2-f733d6936019`)
   - **File Name Override** (optional): Leave empty to use current file name

3. Configuration is saved to:
   ```
   C:\Users\rkambham\AppData\Local\Temp\NPPPlugin\config.json
   ```

### Updating Configuration

Run **ConfigureAPI** again anytime to update your settings. Existing values will be shown as defaults.

## Usage

### Upload XML File

1. Open an XML file in Notepad++
2. Run: **Plugins** → **Python Script** → **UploadXMLToAPI**
3. Review the upload confirmation dialog showing:
   - File name
   - File size (in KB)
   - API endpoint
4. Click **OK** to proceed with upload
5. View the response in the message box

### What Happens During Upload

The plugin will:
1. ✅ Read the current XML file content from Notepad++
2. ✅ Calculate file size in KB (rounded up, using ceiling)
3. ✅ Load API configuration from config file
4. ✅ Construct the API request with:
   - Query parameters: `Name` and `SizeKb`
   - Headers: `Accept`, `Content-Type`, `Authorization`, `X-Ingr-TenantId`, `X-Ingr-OrgId`
5. ✅ Send POST request to the API endpoint
6. ✅ Display response status and result

## Example API Request

The plugin generates a request equivalent to:

```bash
curl --location 'http://localhost:810/api/v2/SDA/ImportData?Name=%27Lilliana.xml%27&SizeKb=5' \
--header 'Accept: application/json, text/javascript, */*; q=0.01' \
--header 'X-Ingr-TenantId: 1' \
--header 'X-Ingr-OrgId: 5377fd8c-2461-40fa-bda2-f733d6936019' \
--header 'Content-Type: application/xml' \
--header 'Authorization: Bearer <your-token>' \
--data '<XML content from file>'
```

## Troubleshooting

### "Configuration file not found"

**Solution**: Run **ConfigureAPI** to create the configuration file first.

### "Error loading configuration"

**Solution**: The config file may be corrupted. Run **ConfigureAPI** again to recreate it.

### "HTTP Error 401: Unauthorized"

**Solution**: Your authentication token may be expired or invalid. Update it using **ConfigureAPI**.

### "HTTP Error 400: Bad Request"

**Possible causes**:
- XML content is invalid
- Required headers are missing
- Check your API endpoint URL

**Solution**: Verify your configuration and XML file content.

### "The current file is empty"

**Solution**: Open an XML file with content before running the upload script.

### Python Version Issues

If you're getting errors related to Python version:
- Ensure you have **PythonScript 3.x** (alpha) installed, not the older 1.x version
- You can check this in **Plugins** → **Python Script** → **Configuration**

## Configuration File Structure

The configuration is stored as JSON:

```json
{
  "api_endpoint": "http://localhost:810/api/v2/SDA/ImportData",
  "auth_token": "Bearer your-token-here",
  "tenant_id": "1",
  "org_id": "5377fd8c-2461-40fa-bda2-f733d6936019",
  "file_name_override": ""
}
```

You can manually edit this file if needed:
```
C:\Users\rkambham\AppData\Local\Temp\NPPPlugin\config.json
```

## Advanced Usage

### Keyboard Shortcuts

You can assign keyboard shortcuts to the scripts:

1. Go to **Settings** → **Shortcut Mapper** → **Plugin commands**
2. Find **ConfigureAPI** and **UploadXMLToAPI**
3. Assign your preferred keyboard shortcuts (e.g., `Ctrl+Alt+C` for Configure, `Ctrl+Alt+U` for Upload)

### Using Python 3.8 Libraries

If you want to use libraries from your installed Python 3.8:

1. Go to **Plugins** → **Python Script** → **Configuration**
2. Enable **"Prefer installed python libraries"**
3. Install desired libraries using `pip3 install <library>` in your Python 3.8 environment

## Support

For issues or questions:
- Check the configuration file at `C:\Users\rkambham\AppData\Local\Temp\NPPPlugin\config.json`
- Verify API endpoint is accessible
- Ensure authentication token is valid
- Check Notepad++ console for detailed error messages

## License

This plugin is provided as-is for use with Notepad++.
