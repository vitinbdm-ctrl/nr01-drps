# 🧠 NR-01 DRPS — Diagnóstico de Riscos Psicossociais
**Sistema automatizado de análise psicossocial conforme NR-01 (Portaria MTE 1.419/2024)**

---

## 📁 Estrutura dos Arquivos

```
nr01_app/
├── app.py            # Interface principal (Streamlit)
├── logic.py          # Lógica de pontuação, tópicos e matriz de risco
├── charts.py         # Geração de gráficos (Matplotlib / Seaborn)
├── pdf_export.py     # Exportação para PDF (ReportLab)
├── requirements.txt  # Dependências Python
└── README.md         # Este arquivo
```

---

## ⚙️ Instalação Passo a Passo

### Pré-requisitos
- **Python 3.9 ou superior** instalado ([download](https://www.python.org/downloads/))
- **Pip** (incluído com Python)

---

### Passo 1 — Abra o terminal

- **Windows:** Pressione `Win + R`, digite `cmd` e pressione Enter
- **Mac/Linux:** Abra o Terminal

---

### Passo 2 — Navegue até a pasta do projeto

```bash
cd caminho/para/nr01_app
```

Exemplo no Windows:
```bash
cd C:\Users\SeuNome\Desktop\nr01_app
```

---

### Passo 3 — Crie um ambiente virtual (recomendado)

```bash
# Criar ambiente
python -m venv venv

# Ativar no Windows:
venv\Scripts\activate

# Ativar no Mac/Linux:
source venv/bin/activate
```

---

### Passo 4 — Instale as dependências

```bash
pip install -r requirements.txt
```

> Aguarde o download (pode levar 1-3 minutos na primeira vez).

---

### Passo 5 — Inicie o sistema

```bash
streamlit run app.py
```

O terminal exibirá algo como:
```
  You can now view your Streamlit app in your browser.
  Local URL: http://localhost:8501
```

O navegador abrirá automaticamente. Se não abrir, acesse: **http://localhost:8501**

---

## 📂 Como Preparar o Arquivo de Entrada

O sistema lê qualquer exportação do **Microsoft Forms** em `.xlsx` ou `.csv`
com a seguinte estrutura (padrão do modelo NR-01 fornecido):

| Coluna | Conteúdo |
|--------|---------|
| A | Carimbo de data/hora |
| B | Cargo / Função |
| **C** | **Setor** ← detectado automaticamente |
| D..AX | **Q01 a Q50** — respostas do questionário (escala 0-4) |

> **Importante:** o cabeçalho deve estar na **linha 4** (padrão do modelo Excel fornecido).
> Para arquivos CSV exportados diretamente do Forms, o cabeçalho pode estar na linha 1.

### Escala aceita
- **0 a 4** (padrão Microsoft Forms com 5 opções)
- Convertida automaticamente para a escala **1 a 3** da NR-01

---

## 🔄 Como Usar o Sistema

### 1. Upload
- Na barra lateral, clique em **Browse files** e selecione o arquivo `.xlsx` ou `.csv`

### 2. Aba "Análise por Setor"
- Selecione o setor no dropdown
- Veja o resumo de gravidade e o gráfico por tópico

### 3. Aba "Visão Geral da Empresa"
- Comparação entre todos os setores (heatmap + radar + barras)

### 4. Aba "Probabilidade & Risco" ← **principal**
- Selecione o setor
- Para cada um dos 13 tópicos, selecione a **Probabilidade** (1-Baixa / 2-Média / 3-Alta)
- O sistema calcula automaticamente a **Matriz de Risco NR-01**

### 5. Aba "Relatório & PDF"
- Preencha a identificação na barra lateral (nome, CRP, CNPJ, data)
- Clique em **Exportar Relatório em PDF**
- Também é possível exportar a tabela completa em **Excel**

---

## 🧮 Lógica de Cálculo

### Escala 0-4 → 1-3
```
Pontuação NR-01 = 1 + (resposta_forms / 4) × 2
```

### Inversão de perguntas
Perguntas com lógica **Invertida** (quanto mais positiva a resposta, maior o risco):
```
Pontuação Corrigida = 4 - Pontuação Normalizada
```

### Classificação de Gravidade
| Média | Classificação |
|-------|--------------|
| ≤ 1.5 | Baixa |
| 1.5 – 2.5 | Média |
| > 2.5 | Alta |

### Matriz de Risco NR-01
| Gravidade \ Probabilidade | Baixa | Média | Alta |
|---------------------------|-------|-------|------|
| **Baixa** | Baixo | Baixo | Médio |
| **Média** | Baixo | Médio | Alto |
| **Alta** | Médio | Alto | Crítico |

---

## 🗺️ Mapeamento de Perguntas por Tópico

| Tópico | Perguntas | Lógica |
|--------|-----------|--------|
| T01 - Assédio | Q01, Q02, Q03, Q04, Q05 | D, **I**, **I**, D, **I** |
| T02 - Suporte | Q06, Q07, Q08, Q09, Q10 | **I**, **I**, **I**, **I**, **I** |
| T03 - Mudanças | Q11, Q12, Q13, Q14 | D, **I**, D, **I** |
| T04 - Clareza | Q15, Q16, Q17, Q18 | **I**, **I**, **I**, **I** |
| T05 - Recompensas | Q19, Q20, Q21 | **I**, **I**, D |
| T06 - Autonomia | Q22, Q23, Q24, Q25 | **I**, **I**, D, D |
| T07 - Justiça | Q26, Q27, Q28, Q29 | **I**, **I**, **I**, D |
| T08 - Violência | Q30, Q31, Q32 | D, D, D |
| T09 - Subcarga | Q33, Q34, Q35, Q36 | D, D, D, D |
| T10 - Sobrecarga | Q37, Q38, Q39, Q40 | D, D, D, **I** |
| T11 - Relacionamentos | Q41, Q42, Q43 | D, D, **I** |
| T12 - Comunicação | Q44, Q45, Q46, Q47 | D, D, D, **I** |
| T13 - Remoto | Q48, Q49, Q50 | D, D, **I** |

**D** = Direta | **I** = Invertida

---

## 🛑 Solução de Problemas

| Problema | Solução |
|---------|---------|
| "Coluna 'Setor' não encontrada" | Verifique se o arquivo tem a coluna de setor corretamente nomeada |
| "Esperadas 50 colunas" | Confira se o arquivo possui as 50 perguntas completas |
| Navegador não abre | Acesse manualmente: http://localhost:8501 |
| Erro de módulo não encontrado | Rode novamente: `pip install -r requirements.txt` |

---

## 📞 Suporte Técnico
Para dúvidas técnicas, verifique se todos os arquivos estão na mesma pasta
e que o ambiente virtual está ativado antes de iniciar o sistema.
