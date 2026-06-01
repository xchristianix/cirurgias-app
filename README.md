# 🏥 Painel de Cirurgias HC FMUSP

Dashboard interativo com histórico de cirurgias realizadas no HC FMUSP (ICHC) de 2015 a 2026.
Todos os dados já estão embutidos no repositório — usuários só consultam, sem upload.

---

## 📁 Estrutura do Projeto

```
cirurgias_app/
├── app.py                          ← Aplicação Streamlit
├── requirements.txt                ← Dependências
├── README.md
├── .gitignore                      ← Protege o secrets.toml
├── .streamlit/
│   ├── config.toml                 ← Tema visual
│   └── secrets.toml                ← Senha (NÃO sobe ao GitHub)
└── data/
    └── cirurgias_consolidado.parquet  ← Base 2015–2026 (~1,7 MB)
```

---

## ☁️ Deploy no Streamlit Community Cloud (passo a passo)

### 1. Suba o projeto para o GitHub
```bash
git init
git add .
git commit -m "Inicial"
git remote add origin https://github.com/SEU_USUARIO/cirurgias-hcfmusp.git
git push -u origin main
```
> ⚠️ O `.gitignore` já protege o `secrets.toml`. Confirme antes de fazer push.

### 2. Acesse https://share.streamlit.io
- Clique em **"New app"**
- Selecione o repositório e o arquivo `app.py`
- Em **"Advanced settings" → Secrets**, cole:
```toml
[auth]
password = "sua_senha_aqui"
```
- Clique em **Deploy** — em ~2 minutos o site estará no ar.

---

## 🔄 Como atualizar os dados (novo ano ou novo período)

1. Gere o novo extrato do MV Soul (.csv) com o mesmo formato histórico
2. Rode o script `scripts/consolidar.py` localmente para regenerar o parquet
3. Substitua `data/cirurgias_consolidado.parquet` pelo novo arquivo
4. Faça commit e push — o Streamlit Cloud atualiza automaticamente

---

## 🔧 Filtros aplicados nos dados

| Filtro | Aba Centro | Aba Especialidade |
|--------|:----------:|:-----------------:|
| EMPRESA = ICHC | ✅ | ✅ |
| Avisos únicos (sem duplicatas) | ✅ | ✅ |
| CONVENIO = SUS | ❌ | ✅ |
| TP_CIRURGIA (CC 9 PAMB) | — | Eletiva / Extra / Reserva |
| CO → Obstetrícia (Internado) | — | ✅ |

---

## 🛠️ Rodar localmente

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
