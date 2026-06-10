# Plano — Sistema OMR Online com Streamlit

## Objetivo

Transformar a aplicação desktop (CustomTkinter) do sistema de Leitura Automática de Gabaritos em uma **aplicação web moderna**, acessível pelo navegador de qualquer dispositivo (PC, tablet ou celular), e hospedada **gratuitamente** no [Streamlit Community Cloud](https://streamlit.io/cloud).

---

## Por Que Streamlit?

| Critério | Streamlit | Flask/FastAPI | Gradio |
|---|---|---|---|
| Curva de aprendizado | ✅ Baixíssima | ⚠️ Média | ✅ Baixa |
| Deploy gratuito | ✅ Sim (Community Cloud) | ❌ Requer servidor | ⚠️ Hugging Face |
| Upload de arquivos | ✅ Nativo | Manual | ✅ Nativo |
| Download de arquivos | ✅ `st.download_button` | Manual | ✅ |
| Barra de progresso | ✅ `st.progress` | Manual | ❌ |
| Log em tempo real | ✅ `st.status` / `st.write` | Manual | ❌ |
| Visualização de imagens | ✅ `st.image` | Manual | ✅ |
| Compatibilidade com cv2/pandas | ✅ Plena | ✅ Plena | ✅ |
| Manutenção / comunidade | ✅ Enorme | ✅ Enorme | ⚠️ Menor |

> **Conclusão:** O Streamlit é a escolha ideal para esse projeto — os módulos `generator.py`, `reader.py` e `exporter.py` já existem e **não precisam ser reescritos**. Apenas a interface (atualmente em `gui.py`) será substituída por código Streamlit.

---

## Arquitetura da Versão Web

```
Leitor-python/
│
├── app_streamlit.py       # [NEW] Interface web Streamlit (substitui gui.py)
├── generator.py           # [MANTER] Sem alterações
├── reader.py              # [MANTER] Sem alterações
├── exporter.py            # [MANTER] Sem alterações
│
├── requirements.txt       # [NEW] Lista de dependências para o deploy
├── .streamlit/
│   └── config.toml        # [NEW] Configurações de tema da UI
│
├── main.py                # [MANTER] Continua funcionando para desktop
└── gui.py                 # [MANTER] Continua funcionando para desktop
```

---

## Mudanças Técnicas de Adaptação para Web

### Adaptação de E/S (Arquivo → Bytes)
O Streamlit não trabalha com arquivos no disco do usuário — ele usa `UploadedFile` (BytesIO) e `st.download_button` para enviar dados. As funções dos módulos existentes precisam de wrappers mínimos:
- `generator.py`: Gerar o gabarito para um buffer de bytes em vez de `caminho_saida` direto.
- `reader.py`: Receber bytes de imagem (`np.frombuffer` + `cv2.imdecode`) em vez de caminho.
- `exporter.py`: Gerar o Excel para um buffer de bytes (`BytesIO`) em vez de arquivo.

### Processamento em Lote sem Travamento
No Streamlit, não existe threading nativo para progresso visual. Usaremos `st.progress()` + loop síncrono com `st.status()` que atualiza o progresso a cada arquivo processado — isso funciona perfeitamente para a escala de uso do sistema (dezenas de arquivos por vez).

---

## Detalhes das Mudanças por Arquivo

### [NEW] `app_streamlit.py`
Interface completa no Streamlit com:
- **Sidebar**: Seletor de questões (10, 12, 14, 16, 20, 24, 26, 32, 48, 52), formato de alternativas (A-D / A-E), botão "Gerar Gabarito" com download.
- **Área Principal**:
  - Upload múltiplo de imagens (`st.file_uploader` com `accept_multiple_files=True`).
  - Preview em grade das imagens recebidas.
  - Botão "Processar e Corrigir" com `st.progress` + `st.status` com log por arquivo.
  - Tabela interativa dos resultados com `st.dataframe`.
  - Botão de download da planilha `.xlsx` com `st.download_button`.
  - Preview das imagens de debug (gabaritos processados com marcações coloridas).

### [NEW] `requirements.txt`
```
streamlit>=1.44.0
opencv-python-headless>=4.9.0
numpy>=1.24,<2
pandas>=1.5
openpyxl>=3.1
Pillow>=10.0
```

> **Nota importante:** No ambiente de produção Streamlit Cloud, usa-se `opencv-python-headless` (sem dependências de interface gráfica do sistema operacional) em vez de `opencv-python`. Localmente ambos funcionam.

### [NEW] `.streamlit/config.toml`
Configurações de tema personalizado, cabeçalho e layout wide.

---

## Plano de Hospedagem — Streamlit Community Cloud

### Pré-requisitos
1. Conta gratuita em [github.com](https://github.com) (para hospedar o código).
2. Conta gratuita em [streamlit.io/cloud](https://streamlit.io/cloud) (vinculada ao GitHub).

### Passo a Passo de Deploy

```
1. Criar um repositório no GitHub (público ou privado)
2. Fazer upload dos arquivos do projeto para o repositório
3. Acessar share.streamlit.io → "New app"
4. Selecionar o repositório e indicar o arquivo: app_streamlit.py
5. Clicar em "Deploy" — pronto!
```

A URL gerada será do tipo:
```
https://seuusuario-leitor-omr.streamlit.app
```

### Limites do Plano Gratuito (Community Cloud)
| Recurso | Limite |
|---|---|
| Número de apps | 1 app público por conta |
| RAM | 1 GB |
| CPU | Compartilhada |
| Armazenamento em disco | Efêmero (sem persistência entre sessões) |
| Inatividade | App "duerme" após 7 dias sem acesso (reativa sozinho) |

> Para escolas com uso frequente, o limite de 1 GB de RAM é suficiente para processar até ~50 imagens por sessão.

---

## Plano de Trabalho e Checklist

### Fase 1 — Adaptação dos Módulos para Web
- [ ] Criar wrappers de bytes em `generator.py` (função `gerar_gabarito_bytes`)
- [ ] Criar wrapper de bytes em `reader.py` (função `processar_gabarito_bytes`)
- [ ] Criar wrapper de bytes em `exporter.py` (função `exportar_resultados_bytes`)

### Fase 2 — Interface Streamlit
- [ ] Criar `.streamlit/config.toml` com tema personalizado
- [ ] Criar `app_streamlit.py` — sidebar com configurações e gerador
- [ ] Criar `app_streamlit.py` — área principal com upload múltiplo e preview
- [ ] Criar `app_streamlit.py` — loop de processamento com `st.progress` e `st.status`
- [ ] Criar `app_streamlit.py` — tabela de resultados + download da planilha
- [ ] Criar `app_streamlit.py` — preview das imagens de debug processadas
- [ ] Testar localmente com `streamlit run app_streamlit.py`

### Fase 3 — Deploy
- [ ] Criar `requirements.txt` com dependências e versões corretas
- [ ] Criar repositório GitHub com os arquivos do projeto
- [ ] Fazer deploy no Streamlit Community Cloud
- [ ] Validar funcionamento online com upload de imagens reais

---

## Open Questions

> [!IMPORTANT]
> **Acesso ao GitHub**: Para o deploy gratuito no Streamlit Cloud, o código precisa estar em um repositório GitHub. Você já possui uma conta no GitHub ou prefere que eu crie um script de upload automatizado?

> [!NOTE]
> **Imagens de debug**: Na versão web, as imagens processadas com as marcações coloridas (verde/amarelo) serão exibidas diretamente na página como galeria visual após o processamento, sem necessidade de baixar arquivos. Isso é uma melhoria em relação à versão desktop. Confirma que isso é desejado?

> [!NOTE]
> **Compatibilidade Desktop**: A versão desktop (`main.py` + `gui.py`) continuará funcionando normalmente em paralelo. Nenhum arquivo existente será removido ou quebrado.
