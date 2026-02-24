<#
.SYNOPSIS
    Batch upload XML files from a folder to a REST API endpoint.

.DESCRIPTION
    Reads all .xml files from the specified folder and uploads each one
    to the REST API configured in config.json (same folder as this script).
    Authentication token is read from the clipboard (copy it before running).

.PARAMETER FolderPath
    Path to the folder containing XML files. Defaults to "D:\RestoreDatabase\LoadFiles".

.EXAMPLE
    .\UploadXMLBatch.ps1
    .\UploadXMLBatch.ps1 -FolderPath "C:\MyXmlFiles"
#>

param(
    [string]$FolderPath = "D:\RestoreDatabase\LoadFiles"
)

# ─── Configuration ───────────────────────────────────────────────────────────

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$ConfigFile = Join-Path $ScriptDir "config.json"
# Token is read from the clipboard at runtime

$RequiredFields = @("api_endpoint", "tenant_id", "org_id")

# ─── Helper Functions ────────────────────────────────────────────────────────

function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Write-Host "[$timestamp] [UploadXML] $Message"
}

function Write-Success {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Write-Host "[$timestamp] [UploadXML] $Message" -ForegroundColor Green
}

function Write-Fail {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Write-Host "[$timestamp] [UploadXML] $Message" -ForegroundColor Red
}

function Write-Warn {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Write-Host "[$timestamp] [UploadXML] $Message" -ForegroundColor Yellow
}

# ─── Load Config ─────────────────────────────────────────────────────────────

function Load-Config {
    Write-Log "Loading config from: $ConfigFile"

    if (-not (Test-Path $ConfigFile)) {
        Write-Fail "ERROR: config.json not found at $ConfigFile"
        Write-Host @"

Please create a config.json file with the following fields:
{
    "api_endpoint": "http://...",
    "tenant_id": "...",
    "org_id": "...",
    "file_name_override": ""   (optional)
}
"@
        return $null
    }

    try {
        $config = Get-Content $ConfigFile -Raw | ConvertFrom-Json
        Write-Log "Config loaded successfully"
        return $config
    }
    catch {
        Write-Fail "ERROR loading config: $_"
        return $null
    }
}

# ─── Load Token ──────────────────────────────────────────────────────────────

function Load-Token {
    Write-Log "Reading token from clipboard..."
    Write-Log "PowerShell Edition: $($PSVersionTable.PSEdition) v$($PSVersionTable.PSVersion)"

    $clipText = $null

    # ── Method 1: Try Get-Clipboard (works in PS 5.1 and some PS 7 setups) ──
    try {
        Write-Log "Trying Get-Clipboard..."
        $clipData = Get-Clipboard -ErrorAction Stop
        if ($clipData -is [array]) {
            $clipText = ($clipData -join "").Trim()
        }
        else {
            $clipText = "$clipData".Trim()
        }
        if (-not [string]::IsNullOrWhiteSpace($clipText)) {
            Write-Log "Got token via Get-Clipboard"
        }
        else {
            $clipText = $null
        }
    }
    catch {
        Write-Warn "Get-Clipboard failed: $_"
        $clipText = $null
    }

    # ── Method 2: .NET Windows Forms clipboard (reliable in PS 7 on Windows) ──
    if ([string]::IsNullOrWhiteSpace($clipText)) {
        try {
            Write-Log "Trying .NET Windows Forms clipboard..."
            Add-Type -AssemblyName System.Windows.Forms -ErrorAction Stop
            $clipText = [System.Windows.Forms.Clipboard]::GetText()
            if (-not [string]::IsNullOrWhiteSpace($clipText)) {
                $clipText = $clipText.Trim()
                Write-Log "Got token via Windows Forms Clipboard"
            }
            else {
                $clipText = $null
            }
        }
        catch {
            Write-Warn ".NET clipboard failed: $_"
            $clipText = $null
        }
    }

    # ── Method 3: Shell out to Windows PowerShell 5.1 ──
    if ([string]::IsNullOrWhiteSpace($clipText)) {
        try {
            Write-Log "Trying Windows PowerShell 5.1 subprocess..."
            $clipText = & powershell.exe -NoProfile -Command "Get-Clipboard" 2>$null
            if ($clipText -is [array]) {
                $clipText = ($clipText -join "").Trim()
            }
            else {
                $clipText = "$clipText".Trim()
            }
            if (-not [string]::IsNullOrWhiteSpace($clipText)) {
                Write-Log "Got token via powershell.exe subprocess"
            }
            else {
                $clipText = $null
            }
        }
        catch {
            Write-Warn "powershell.exe subprocess failed: $_"
            $clipText = $null
        }
    }

    # ── Final check ──
    if ([string]::IsNullOrWhiteSpace($clipText)) {
        Write-Fail "ERROR: Could not read token from clipboard using any method!"
        Write-Fail "  Please copy your auth token to the clipboard and try again."
        Write-Fail "  Tip: You can also set the environment variable UPLOAD_AUTH_TOKEN instead."
        return $null
    }

    # Sanitize: remove surrounding quotes, newlines, carriage returns
    $token = $clipText -replace '["''\r\n]', ''
    $token = $token.Trim()

    # Ensure Bearer prefix
    if (-not $token.StartsWith("Bearer ", [System.StringComparison]::OrdinalIgnoreCase)) {
        $token = "Bearer $token"
        Write-Log "Added 'Bearer ' prefix to token"
    }

    Write-Log "Token loaded successfully (length: $($token.Length) chars)"
    Write-Log "Token preview: $($token.Substring(0, [Math]::Min(40, $token.Length)))..."
    return $token
}

# ─── Validate Config ────────────────────────────────────────────────────────

function Validate-Config {
    param($Config)

    $missingFields = @()
    foreach ($field in $RequiredFields) {
        $value = $Config.PSObject.Properties[$field]
        if (-not $value -or [string]::IsNullOrWhiteSpace($value.Value)) {
            $missingFields += $field
        }
    }

    if ($missingFields.Count -gt 0) {
        Write-Fail "ERROR: Missing required config fields: $($missingFields -join ', ')"
        return $false
    }

    return $true
}

# ─── Upload Single XML ──────────────────────────────────────────────────────

function Upload-XmlFile {
    param(
        [PSCustomObject]$Config,
        [string]$AuthToken,
        [string]$FilePath
    )

    $fileName = Split-Path -Leaf $FilePath

    try {
        # Read file content
        $xmlContent = Get-Content $FilePath -Raw -Encoding UTF8

        if ([string]::IsNullOrWhiteSpace($xmlContent)) {
            Write-Warn "SKIPPED: $fileName (file is empty)"
            return @{ Status = "Skipped"; FileName = $fileName; Reason = "Empty file" }
        }

        # Use file_name_override from config if set, otherwise use actual filename
        $uploadFileName = $fileName
        $override = $Config.PSObject.Properties["file_name_override"]
        if ($override -and -not [string]::IsNullOrWhiteSpace($override.Value)) {
            $uploadFileName = $override.Value.Trim()
        }

        # Calculate size in KB (rounded up)
        $byteSize = [System.Text.Encoding]::UTF8.GetByteCount($xmlContent)
        $sizeKb = [math]::Ceiling($byteSize / 1024)

        # URL-encode the filename
        $encodedFileName = [System.Uri]::EscapeDataString($uploadFileName)

        # Build query string
        $queryString = "Name='$encodedFileName'&SizeKb=$sizeKb"

        # Build complete URL
        $apiUrl = $Config.api_endpoint.Trim()
        if ($apiUrl.Contains("?")) {
            $url = "$apiUrl&$queryString"
        }
        else {
            $url = "$apiUrl`?$queryString"
        }

        # Prepare headers
        $tenantId = $Config.tenant_id.Trim()
        $orgId = $Config.org_id.Trim()

        $headers = @{
            "Accept"          = "application/json, text/javascript, */*; q=0.01"
            "X-Ingr-TenantId" = $tenantId
            "X-Ingr-OrgId"    = $orgId
            "Content-Type"    = "application/xml"
            "Authorization"   = $AuthToken
        }

        # Debug output
        Write-Log "=== REQUEST DEBUG INFO ==="
        Write-Log "  File:    $fileName"
        Write-Log "  Upload:  $uploadFileName"
        Write-Log "  URL:     $url"
        Write-Log "  Size:    $byteSize bytes ($sizeKb KB)"
        Write-Log "  Tenant:  $tenantId"
        Write-Log "  Org:     $orgId"
        Write-Log "  Auth:    $($AuthToken.Substring(0, [Math]::Min(50, $AuthToken.Length)))..."
        Write-Log "=========================="

        # Send request
        Write-Log "Sending request for $fileName ..."
        $response = Invoke-RestMethod -Uri $url -Method Post -Headers $headers -Body $xmlContent -ContentType "application/xml; charset=utf-8"

        # Check for errors in response
        $hasErrors = $false
        $errorMessages = @()

        if ($response.Containers) {
            foreach ($container in $response.Containers) {
                if ($container.Errors -and $container.Errors.Count -gt 0) {
                    $hasErrors = $true
                    foreach ($err in $container.Errors) {
                        $errTitle = if ($err.Title) { $err.Title }  else { "Unknown error" }
                        $errDetail = if ($err.Detail) { $err.Detail } else { "" }
                        $errUid = if ($err.UID) { $err.UID }    else { "" }

                        Write-Fail "  IMPORT ERROR: $errTitle"
                        if ($errDetail) { Write-Fail "    Detail: $errDetail" }
                        if ($errUid) { Write-Fail "    UID:    $errUid" }

                        $errorMessages += "- $errTitle $(if ($errDetail) { ": $errDetail" })"
                    }
                }
            }
        }

        if ($hasErrors) {
            Write-Fail "FAILED: $fileName - $($errorMessages.Count) error(s)"
            return @{
                Status   = "Failed"
                FileName = $fileName
                Errors   = $errorMessages
            }
        }
        else {
            Write-Success "SUCCESS: $fileName ($sizeKb KB)"
            return @{
                Status   = "Success"
                FileName = $fileName
                SizeKb   = $sizeKb
            }
        }
    }
    catch {
        $statusCode = $null
        $errorBody = $_.Exception.Message

        if ($_.Exception.Response) {
            $statusCode = [int]$_.Exception.Response.StatusCode

            try {
                $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
                $errorBody = $reader.ReadToEnd()
                $reader.Close()
            }
            catch {
                # Keep the original error message
            }
        }

        Write-Fail "ERROR uploading $fileName"
        if ($statusCode) {
            Write-Fail "  HTTP $statusCode : $errorBody"
        }
        else {
            Write-Fail "  $errorBody"
        }

        return @{
            Status     = "Error"
            FileName   = $fileName
            StatusCode = $statusCode
            Error      = $errorBody
        }
    }
}

# ─── Main ────────────────────────────────────────────────────────────────────

function Main {
    Write-Host ""
    Write-Host "=============================================" -ForegroundColor Cyan
    Write-Host "  XML Batch Upload Script" -ForegroundColor Cyan
    Write-Host "=============================================" -ForegroundColor Cyan
    Write-Host ""

    # Validate source folder
    if (-not (Test-Path $FolderPath)) {
        Write-Fail "ERROR: Folder not found: $FolderPath"
        return
    }

    # Get XML files
    $xmlFiles = Get-ChildItem -Path $FolderPath -Filter "*.xml" -File
    if ($xmlFiles.Count -eq 0) {
        Write-Warn "No XML files found in: $FolderPath"
        return
    }

    Write-Log "Found $($xmlFiles.Count) XML file(s) in: $FolderPath"
    foreach ($f in $xmlFiles) {
        Write-Log "  - $($f.Name)  ($([math]::Ceiling($f.Length / 1024)) KB)"
    }
    Write-Host ""

    # Load configuration
    $config = Load-Config
    if (-not $config) { return }

    # Validate config
    if (-not (Validate-Config -Config $config)) { return }

    # Load token
    $authToken = Load-Token
    if (-not $authToken) { return }

    # Process each file
    $results = @()
    $total = $xmlFiles.Count
    $current = 0

    foreach ($xmlFile in $xmlFiles) {
        $current++
        Write-Host ""
        Write-Host "─── [$current / $total] $($xmlFile.Name) ───" -ForegroundColor Cyan

        $result = Upload-XmlFile -Config $config -AuthToken $authToken -FilePath $xmlFile.FullName
        $results += $result
    }

    # ─── Summary ─────────────────────────────────────────────────────────────

    Write-Host ""
    Write-Host "=============================================" -ForegroundColor Cyan
    Write-Host "  Upload Summary" -ForegroundColor Cyan
    Write-Host "=============================================" -ForegroundColor Cyan

    $successCount = ($results | Where-Object { $_.Status -eq "Success" }).Count
    $failedCount = ($results | Where-Object { $_.Status -eq "Failed" }).Count
    $errorCount = ($results | Where-Object { $_.Status -eq "Error" }).Count
    $skippedCount = ($results | Where-Object { $_.Status -eq "Skipped" }).Count

    Write-Host ""
    Write-Success "  Successful : $successCount"
    if ($failedCount -gt 0) { Write-Fail "  Failed     : $failedCount" }
    if ($errorCount -gt 0) { Write-Fail "  Errors     : $errorCount" }
    if ($skippedCount -gt 0) { Write-Warn "  Skipped    : $skippedCount" }
    Write-Host "  ─────────────────"
    Write-Host "  Total      : $total"
    Write-Host ""

    # List failures
    $failures = $results | Where-Object { $_.Status -in @("Failed", "Error") }
    if ($failures.Count -gt 0) {
        Write-Host "Failed files:" -ForegroundColor Red
        foreach ($f in $failures) {
            Write-Host "  - $($f.FileName): $($f.Error)$($f.Errors -join '; ')" -ForegroundColor Red
        }
        Write-Host ""
    }
}

# Run
Main
