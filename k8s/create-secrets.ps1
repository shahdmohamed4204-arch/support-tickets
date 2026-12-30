param([string]$Namespace = "tickets")

function New-Password {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $rng.GetBytes($bytes)
    $rng.Dispose()
    ([Convert]::ToBase64String($bytes) -replace '[^A-Za-z0-9]', '').Substring(0, 24)
}

kubectl get secret postgres-secret -n $Namespace 2>$null | Out-Null
if ($LASTEXITCODE -eq 0) {
    Write-Host "Secrets already exist. Delete them first if you want new passwords."
    exit 1
}

$pg = New-Password
$rb = New-Password
$jwt = New-Password

kubectl create secret generic postgres-secret -n $Namespace `
    --from-literal=POSTGRES_USER=tickets `
    --from-literal=POSTGRES_PASSWORD=$pg `
    --from-literal=POSTGRES_DB=tickets

kubectl create secret generic rabbitmq-secret -n $Namespace `
    --from-literal=RABBITMQ_DEFAULT_USER=tickets `
    --from-literal=RABBITMQ_DEFAULT_PASS=$rb

kubectl create secret generic app-secret -n $Namespace `
    --from-literal=DATABASE_URL="postgresql+psycopg://tickets:$pg@postgres:5432/tickets" `
    --from-literal=RABBITMQ_URL="amqp://tickets:$rb@rabbitmq:5672/" `
    --from-literal=JWT_SECRET_KEY=$jwt