# Guia de Backup no GitHub

## ✅ Passo 1: Repositório Local Criado

O repositório Git local já foi inicializado e o commit inicial foi feito com sucesso!

## 📝 Passo 2: Criar Repositório no GitHub

1. Acesse https://github.com/jmldmb e faça login
2. Clique no botão **"+"** no canto superior direito
3. Selecione **"New repository"**
4. Preencha:
   - **Repository name**: `Codigos-US` (ou outro nome de sua preferência)
   - **Description**: "Sistema de análises do setor elétrico americano - US Power Data System"
   - **Visibility**: Escolha **Private** (recomendado) ou **Public**
   - **NÃO marque** "Initialize with README" (já temos um)
   - **NÃO marque** "Add .gitignore" (já temos um)
   - **NÃO marque** "Choose a license"
5. Clique em **"Create repository"**

## 🔗 Passo 3: Conectar ao GitHub

Após criar o repositório, execute os comandos abaixo no PowerShell:

```powershell
cd "C:\Users\joao.barbosa\Desktop\Codigos\Codigos US"
git remote add origin https://github.com/jmldmb/Codigos-US.git
git push -u origin main
```

**Nota**: Se você escolher um nome diferente para o repositório, ajuste o comando acima.

## 🔐 Autenticação

Se usar HTTPS, o GitHub pode pedir autenticação:
- **Token de acesso pessoal** (recomendado)
- Ou suas credenciais do GitHub

Para criar um token:
1. GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Generate new token
3. Selecione escopos: `repo` (acesso completo aos repositórios)
4. Copie o token e use como senha quando solicitado

## 📤 Comandos Úteis

### Verificar status:
```bash
git status
```

### Adicionar mudanças futuras:
```bash
git add .
git commit -m "Descrição das mudanças"
git push
```

### Ver histórico:
```bash
git log --oneline
```

## ⚠️ Arquivos Ignorados

O arquivo `.gitignore` foi configurado para ignorar:
- Arquivos de dados grandes (`.xlsx`, `.parquet`, `.csv`)
- Imagens e gráficos (`.png`, `.pdf`)
- Logs (`.log`)
- Arquivos temporários
- Cache do Python (`__pycache__`)

Isso mantém o repositório leve e focado no código fonte.

