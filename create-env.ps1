if (Test-Path .env) {
    Write-Host ".env already exists. Delete it first if you want new passwords."
    exit 1
}

function New-Password {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes)
    $rng.Dispose()
    ([Convert]::ToBase64String($bytes) -replace '[^A-Za-z0-9]', '').Substring(0, 24)
}

@"
POSTGRES_PASSWORD=$(New-Password)
RABBITMQ_PASSWORD=$(New-Password)
"@ | Set-Content -Path .env -Encoding ascii