# Script automatizado para configurar GitHub
# Tenta criar o repositório e fazer push automaticamente

$ErrorActionPreference = "Continue"
$repoName = "Codigos-US"
$username = "jmldmb"
$repoUrl = "https://github.com/$username/$repoName"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Setup Automatizado GitHub" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se estamos no diretório correto
if (-not (Test-Path ".git")) {
    Write-Host "ERRO: Nao estamos em um repositorio Git!" -ForegroundColor Red
    exit 1
}

# Configurar remote
Write-Host "[1/4] Configurando remote origin..." -ForegroundColor Yellow
git remote remove origin 2>$null
git remote add origin "$repoUrl.git"
Write-Host "  OK: Remote configurado" -ForegroundColor Green

# Verificar status
Write-Host "[2/4] Verificando commits locais..." -ForegroundColor Yellow
$commits = git log --oneline | Measure-Object -Line
Write-Host "  OK: $($commits.Lines) commit(s) local(is)" -ForegroundColor Green

# Tentar fazer push
Write-Host "[3/4] Tentando fazer push para GitHub..." -ForegroundColor Yellow
Write-Host "  URL: $repoUrl" -ForegroundColor Gray

$pushOutput = git push -u origin main 2>&1
$pushSuccess = $LASTEXITCODE -eq 0

if ($pushSuccess) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "  SUCESSO! Codigo enviado para GitHub" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Repositorio: $repoUrl" -ForegroundColor Cyan
    Write-Host ""
    exit 0
} else {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Yellow
    Write-Host "  Repositorio ainda nao existe no GitHub" -ForegroundColor Yellow
    Write-Host "========================================" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "PROXIMOS PASSOS:" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "1. Crie o repositorio no GitHub:" -ForegroundColor White
    Write-Host "   Acesse: https://github.com/new" -ForegroundColor Cyan
    Write-Host "   Nome: $repoName" -ForegroundColor White
    Write-Host "   Visibilidade: Private (recomendado)" -ForegroundColor White
    Write-Host "   NAO marque: Initialize with README" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "2. Apos criar, execute novamente:" -ForegroundColor White
    Write-Host "   .\auto_setup_github.ps1" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "OU execute manualmente:" -ForegroundColor White
    Write-Host "   git push -u origin main" -ForegroundColor Cyan
    Write-Host ""
    
    # Abrir o navegador para criar o repositório
    Write-Host "Abrindo GitHub para criar repositorio..." -ForegroundColor Yellow
    Start-Process "https://github.com/new?name=$repoName&description=Sistema+de+analises+do+setor+eletrico+americano"
    
    exit 1
}

