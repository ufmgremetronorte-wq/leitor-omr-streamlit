import streamlit as st
import pandas as pd
import time
from generator import gerar_gabarito_bytes
from reader import processar_gabarito_bytes
from exporter import exportar_resultados_bytes

st.set_page_config(
    page_title="Leitor OMR",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Sidebar
with st.sidebar:
    st.title("⚙️ Configurações")
    
    st.subheader("1. Gerar Gabarito")
    num_questoes = st.selectbox(
        "Número de Questões",
        options=[10, 12, 14, 16, 20, 24, 26, 32, 48, 52],
        index=4
    )
    
    tipo_alts = st.selectbox(
        "Tipo de Alternativas",
        options=['A-D', 'A-E'],
        index=1
    )
    
    if st.button("Gerar Arquivo Padrão", use_container_width=True, type="primary"):
        with st.spinner("Gerando..."):
            gabarito_bytes, mime_type, nome_arq = gerar_gabarito_bytes(num_questoes, tipo_alts, formato='jpg')
            st.success("Gerado!")
            st.download_button(
                label="⬇️ Baixar Gabarito",
                data=gabarito_bytes,
                file_name=nome_arq,
                mime=mime_type,
                use_container_width=True
            )
            
    st.markdown("---")
    st.markdown("""
    **Instruções:**
    1. Gere e imprima o gabarito.
    2. Digitalize ou tire fotos das folhas preenchidas.
    3. Envie as imagens na área central.
    """)

# Main Area
st.title("📝 Leitor de Gabaritos Automático (OMR)")
st.markdown("Faça o upload de uma ou mais imagens de gabaritos para correção automática.")

arquivos_upload = st.file_uploader(
    "Selecione as imagens dos gabaritos (.jpg, .jpeg, .png)",
    type=['jpg', 'jpeg', 'png'],
    accept_multiple_files=True
)

if arquivos_upload:
    st.subheader(f"Imagens Carregadas ({len(arquivos_upload)})")
    
    # Preview
    with st.expander("Ver imagens carregadas"):
        cols = st.columns(min(4, max(1, len(arquivos_upload))))
        for i, arq in enumerate(arquivos_upload):
            cols[i % 4].image(arq, caption=arq.name, use_column_width=True)
            
    if st.button("🚀 Processar e Corrigir", type="primary", use_container_width=True):
        resultados = []
        imagens_debug = []
        
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # O container status agrupa os logs
        with st.status("Processando gabaritos...", expanded=True) as status:
            for i, arq in enumerate(arquivos_upload):
                nome = arq.name
                bytes_img = arq.getvalue()
                
                status_text.text(f"Processando {i+1}/{len(arquivos_upload)}: {nome}")
                st.write(f"⏳ Lendo {nome}...")
                
                try:
                    respostas, img_debug_bytes = processar_gabarito_bytes(bytes_img, num_questoes, tipo_alts)
                    resultados.append({
                        "arquivo": nome,
                        "respostas": respostas
                    })
                    if img_debug_bytes:
                        imagens_debug.append((nome, img_debug_bytes))
                    st.write(f"✅ Sucesso: {nome}")
                except Exception as e:
                    st.write(f"❌ Erro em {nome}: {str(e)}")
                    st.error(f"Erro em {nome}: {str(e)}")
                
                # Atualizar progresso
                progress_bar.progress((i + 1) / len(arquivos_upload))
                
            status.update(label="Processamento concluído!", state="complete", expanded=False)
            
        # Exibir Resultados
        if resultados:
            st.success(f"{len(resultados)} gabaritos processados com sucesso!")
            
            # Gerar Excel
            try:
                excel_bytes = exportar_resultados_bytes(resultados)
                
                col1, col2 = st.columns([1, 1])
                with col1:
                    st.download_button(
                        label="📊 Baixar Planilha de Resultados (.xlsx)",
                        data=excel_bytes,
                        file_name="resultados_omr.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True,
                        type="primary"
                    )
            except Exception as e:
                st.error(f"Erro ao gerar planilha: {e}")
                
            st.subheader("Auditoria Visual (Imagens Processadas)")
            if imagens_debug:
                cols_debug = st.columns(2)
                for i, (nome, img_bytes) in enumerate(imagens_debug):
                    cols_debug[i % 2].image(img_bytes, caption=f"Processado: {nome}", use_column_width=True)
