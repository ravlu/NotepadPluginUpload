<#
.SYNOPSIS
    Batch upload XML files from a folder to a REST API endpoint.

.DESCRIPTION
    Reads all .xml files from the specified folder and uploads each one
    to the REST API configured in config.json (same folder as this script).
    Authentication token is read from token.txt.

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

$ScriptDir   = Split-Path -Parent $MyInvocation.MyCommand.Definition
$ConfigFile  = Join-Path $ScriptDir "config.json"
#$TokenFile   = Join-Path $ScriptDir "token.txt"
$TokenFile   = "D:\token.txt"

$RequiredFields = @("api_endpoint", "tenant_id", "org_id")

# OAuth 2.0 Configuration (Authorization Code + PKCE)
$OAuthAuthUrl     = "https://sandbox.intergraphsmartcloud.com/oauth2/aus49bm98pVnWAl0P0x7/v1/authorize"
$OAuthTokenUrl    = "https://sandbox.intergraphsmartcloud.com/oauth2/aus49bm98pVnWAl0P0x7/v1/token"
$OAuthClientId    = "0oa49bn6b9JJzIFu40x7"
$OAuthScope       = "ingr.api"
$OAuthAudience    = "5377fd8c-2461-40fa-bda2-f733d693601"
$OAuthRedirectUri = "https://preview.powerbi.com/views/oauthredirect.html"

# Ensure TLS 1.2
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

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
    Write-Log "Loading token from: $TokenFile"

    if (-not (Test-Path $TokenFile)) {
        Write-Fail "ERROR: token.txt not found at $TokenFile"
        Write-Host "Please create token.txt in the script folder with your auth token."
        return $null
    }

    try {
        $token = (Get-Content $TokenFile -Raw).Trim()

        if ([string]::IsNullOrWhiteSpace($token)) {
            Write-Fail "ERROR: token.txt is empty!"
            return $null
        }

        # Ensure Bearer prefix
        if (-not $token.StartsWith("Bearer ", [System.StringComparison]::OrdinalIgnoreCase)) {
            $token = "Bearer $token"
            Write-Log "Added 'Bearer ' prefix to token"
        }

        Write-Log "Token loaded successfully (length: $($token.Length) chars)"
        return $token
    }
    catch {
        Write-Fail "ERROR loading token: $_"
        return $null
    }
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

# ─── OAuth Functions ────────────────────────────────────────────────────────

function New-PkcePair {
    $bytes = New-Object byte[] 32
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $codeVerifier = [Convert]::ToBase64String($bytes) -replace '\+','-' -replace '/','_' -replace '='

    $sha256 = [System.Security.Cryptography.SHA256]::Create()
    $challengeBytes = $sha256.ComputeHash([System.Text.Encoding]::ASCII.GetBytes($codeVerifier))
    $codeChallenge = [Convert]::ToBase64String($challengeBytes) -replace '\+','-' -replace '/','_' -replace '='

    return @{
        Verifier  = $codeVerifier
        Challenge = $codeChallenge
    }
}

function Open-LoginPopup {
    param([string]$AuthUrl)

    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.Application]::EnableVisualStyles()

    # Set IE11 rendering mode for this process
    $exeName = [System.IO.Path]::GetFileName([System.Diagnostics.Process]::GetCurrentProcess().MainModule.FileName)
    $regPath = "HKCU:\Software\Microsoft\Internet Explorer\Main\FeatureControl\FEATURE_BROWSER_EMULATION"
    if (-not (Test-Path $regPath)) { New-Item -Path $regPath -Force | Out-Null }
    Set-ItemProperty -Path $regPath -Name $exeName -Value 11001 -Type DWord

    $script:capturedUrl = ""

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
        if ($url.StartsWith($OAuthRedirectUri)) {
            $script:capturedUrl = $url
            $form.Close()
        }
    })

    $form.Controls.Add($web)
    $web.Navigate($AuthUrl)
    [void]$form.ShowDialog()

    return $script:capturedUrl
}

function Invoke-TokenExchange {
    param(
        [string]$AuthCode,
        [string]$CodeVerifier
    )

    $body = @{
        grant_type    = "authorization_code"
        client_id     = $OAuthClientId
        code          = $AuthCode
        redirect_uri  = $OAuthRedirectUri
        code_verifier = $CodeVerifier
        audience      = $OAuthAudience
    }

    try {
        $response = Invoke-RestMethod -Uri $OAuthTokenUrl -Method Post -Body $body -ContentType "application/x-www-form-urlencoded"
        if ($response.access_token) {
            Write-Log "Token obtained successfully (length: $($response.access_token.Length))"
            return $response.access_token
        }
        Write-Fail "No access_token in token response"
        return $null
    }
    catch {
        Write-Fail "Token exchange failed: $_"
        return $null
    }
}

function Invoke-OAuthLogin {
    Write-Log "Starting OAuth login flow..."

    # Generate PKCE pair
    $pkce = New-PkcePair
    Write-Log "PKCE pair generated"

    # Build authorization URL
    $authParams = @(
        "client_id=$OAuthClientId",
        "response_type=code",
        "scope=$OAuthScope",
        "redirect_uri=$([System.Uri]::EscapeDataString($OAuthRedirectUri))",
        "state=5377fd8c-2461-40fa-bda2-f733d6936019",
        "code_challenge=$($pkce.Challenge)",
        "code_challenge_method=S256",
        "audience=$OAuthAudience"
    )
    $authUrl = "$OAuthAuthUrl`?$($authParams -join '&')"
    Write-Log "Auth URL: $authUrl"

    # Open login popup
    Write-Log "Opening login popup..."
    $redirectUrl = Open-LoginPopup -AuthUrl $authUrl

    if ([string]::IsNullOrEmpty($redirectUrl)) {
        Write-Fail "Login was cancelled or popup failed"
        return $null
    }

    Write-Log "Redirect URL captured: $($redirectUrl.Substring(0, [math]::Min(100, $redirectUrl.Length)))"

    # Parse authorization code from redirect URL
    $uri = [System.Uri]$redirectUrl
    $authCode = $null
    $queryPairs = $uri.Query.TrimStart('?').Split('&')
    foreach ($pair in $queryPairs) {
        $kv = $pair.Split('=', 2)
        if ($kv[0] -eq 'code' -and $kv.Length -eq 2) {
            $authCode = [System.Uri]::UnescapeDataString($kv[1])
            break
        }
    }

    if ([string]::IsNullOrEmpty($authCode)) {
        Write-Fail "No authorization code found in redirect URL"
        return $null
    }

    Write-Log "Authorization code received, exchanging for token..."
    $token = Invoke-TokenExchange -AuthCode $authCode -CodeVerifier $pkce.Verifier

    if ($token) {
        # Save token to file
        [System.IO.File]::WriteAllText($TokenFile, $token)
        Write-Success "Token saved to $TokenFile"

        # Return with Bearer prefix
        if (-not $token.StartsWith("Bearer ", [System.StringComparison]::OrdinalIgnoreCase)) {
            return "Bearer $token"
        }
        return $token
    }

    Write-Fail "Failed to obtain token"
    return $null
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
        $sizeKb   = [math]::Ceiling($byteSize / 1024)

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
        $orgId    = $Config.org_id.Trim()

        $headers = @{
            "Accept"           = "application/json, text/javascript, */*; q=0.01"
            "X-Ingr-TenantId"  = $tenantId
            "X-Ingr-OrgId"     = $orgId
            "Content-Type"     = "application/xml"
            "Authorization"    = $AuthToken
        }

        # Debug output
        Write-Log "=== REQUEST DEBUG INFO ==="
        Write-Log "  File:    $fileName"
        Write-Log "  Upload:  $uploadFileName"
        Write-Log "  URL:     $url"
        Write-Log "  Size:    $byteSize bytes ($sizeKb KB)"
        Write-Log "  Tenant:  $tenantId"
        Write-Log "  Org:     $orgId"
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
                        $errTitle  = if ($err.Title)  { $err.Title }  else { "Unknown error" }
                        $errDetail = if ($err.Detail) { $err.Detail } else { "" }
                        $errUid    = if ($err.UID)    { $err.UID }    else { "" }

                        Write-Fail "  IMPORT ERROR: $errTitle"
                        if ($errDetail) { Write-Fail "    Detail: $errDetail" }
                        if ($errUid)    { Write-Fail "    UID:    $errUid" }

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
        $errorBody  = $_.Exception.Message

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

        # Return AuthError for 401/403 to trigger OAuth login
        if ($statusCode -eq 401 -or $statusCode -eq 403) {
            Write-Warn "Authorization error detected (HTTP $statusCode), will trigger OAuth login"
            return @{
                Status     = "AuthError"
                FileName   = $fileName
                StatusCode = $statusCode
            }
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
    if (-not $authToken) {
        # No token file - try OAuth login directly
        Write-Warn "No token available, initiating OAuth login..."
        $authToken = Invoke-OAuthLogin
        if (-not $authToken) {
            Write-Fail "OAuth login failed, aborting"
            return
        }
    }

    # Process each file
    $results  = @()
    $total    = $xmlFiles.Count
    $current  = 0

    foreach ($xmlFile in $xmlFiles) {
        $current++
        Write-Host ""
        Write-Host "─── [$current / $total] $($xmlFile.Name) ───" -ForegroundColor Cyan

        $result = Upload-XmlFile -Config $config -AuthToken $authToken -FilePath $xmlFile.FullName

        # If auth error, trigger OAuth login and retry this file
        if ($result.Status -eq "AuthError") {
            Write-Warn "Authorization failed, initiating OAuth login..."
            $newToken = Invoke-OAuthLogin
            if ($newToken) {
                $authToken = $newToken
                Write-Log "Retrying $($xmlFile.Name) with new token..."
                $result = Upload-XmlFile -Config $config -AuthToken $authToken -FilePath $xmlFile.FullName
            }
            else {
                Write-Fail "OAuth login failed, aborting remaining uploads"
                $results += $result
                break
            }
        }

        $results += $result
    }

    # ─── Summary ─────────────────────────────────────────────────────────────

    Write-Host ""
    Write-Host "=============================================" -ForegroundColor Cyan
    Write-Host "  Upload Summary" -ForegroundColor Cyan
    Write-Host "=============================================" -ForegroundColor Cyan

    $successCount = ($results | Where-Object { $_.Status -eq "Success" }).Count
    $failedCount  = ($results | Where-Object { $_.Status -eq "Failed" }).Count
    $errorCount   = ($results | Where-Object { $_.Status -eq "Error" }).Count
    $skippedCount = ($results | Where-Object { $_.Status -eq "Skipped" }).Count

    Write-Host ""
    Write-Success "  Successful : $successCount"
    if ($failedCount -gt 0)  { Write-Fail "  Failed     : $failedCount" }
    if ($errorCount -gt 0)   { Write-Fail "  Errors     : $errorCount" }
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
