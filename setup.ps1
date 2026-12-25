# One-step setup on Windows: virtual environment, dependencies, hidapi.dll (checksum verified) and a starter layout.
#   powershell -ExecutionPolicy Bypass -File setup.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$py = if (Get-Command py -ErrorAction SilentlyContinue) { @("py", "-3") } else { @("python") }
& $py[0] $py[1..($py.Length - 1)] -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --quiet --upgrade pip
& .\.venv\Scripts\python.exe -m pip install --quiet -r requirements.txt

if (-not (Test-Path hidapi.dll)) {
    $url = "https://github.com/libusb/hidapi/releases/download/hidapi-0.16.0/hidapi-win.zip"
    $sha = "ba51f9953914bb5071e8ca7b264271564f186d12f6e6c530f08c61f62e7fab3e"
    $zip = Join-Path $env:TEMP "hidapi-win.zip"
    Invoke-WebRequest $url -OutFile $zip
    if ((Get-FileHash $zip -Algorithm SHA256).Hash.ToLower() -ne $sha) { throw "hidapi-win.zip checksum mismatch" }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $z = [IO.Compression.ZipFile]::OpenRead($zip)
    $entry = $z.Entries | Where-Object FullName -eq "x64/hidapi.dll"
    [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, (Join-Path $PSScriptRoot "hidapi.dll"), $true)
    $z.Dispose(); Remove-Item $zip
}

if (-not (Test-Path pages.yaml)) { Copy-Item pages.example.yaml pages.yaml }
Write-Host "Done. Close the Elgato app, then run:  run.cmd"
