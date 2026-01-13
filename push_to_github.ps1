# Script para fazer push do código para o GitHub
# Execute este script após criar o repositório no GitHub

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Push para GitHub - Codigos US" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Verificar se estamos no diretório correto
if (-not (Test-Path ".git")) {
    Write-Host "ERRO: Nao estamos em um repositorio Git!" -ForegroundColor Red
    Write-Host "Execute este script dentro do diretorio 'Codigos US'" -ForegroundColor Red
    exit 1
}

# Nome do repositório (ajuste se necessário)
$repoName = "Codigos-US"
$username = "jmldmb"

Write-Host "Configurando remote origin..." -ForegroundColor Yellow
git remote remove origin 2>$null
git remote add origin "https://github.com/$username/$repoName.git"

Write-Host ""
Write-Host "Verificando status..." -ForegroundColor Yellow
git status --short

Write-Host ""
Write-Host "Fazendo push para GitHub..." -ForegroundColor Yellow
Write-Host "Nota: Voce pode precisar autenticar (token ou credenciais)" -ForegroundColor Yellow
Write-Host ""

git push -u origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "  SUCESSO! Codigo enviado para GitHub" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
    Write-Host ""
    Write-Host "Repositorio: https://github.com/$username/$repoName" -ForegroundColor Cyan
} else {
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Red
    Write-Host "  ERRO ao fazer push" -ForegroundColor Red
    Write-Host "========================================" -ForegroundColor Red
    Write-Host ""
    Write-Host "Possiveis causas:" -ForegroundColor Yellow
    Write-Host "1. Repositorio ainda nao foi criado no GitHub" -ForegroundColor Yellow
    Write-Host "2. Problemas de autenticacao" -ForegroundColor Yellow
    Write-Host "3. Nome do repositorio diferente" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Verifique:" -ForegroundColor Yellow
    Write-Host "- Se o repositorio existe em: https://github.com/$username/$repoName" -ForegroundColor Yellow
    Write-Host "- Se voce tem permissao para fazer push" -ForegroundColor Yellow
}

