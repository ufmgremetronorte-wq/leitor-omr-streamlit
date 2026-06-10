import pandas as pd
import os

def exportar_resultados(dados, num_questoes, caminho_saida):
    """
    Recebe uma lista de dicionários contendo os resultados da leitura dos gabaritos,
    cria um DataFrame do Pandas e exporta para Excel ou CSV de forma estruturada.
    
    dados: Lista de dicionários contendo {'Nome_do_Arquivo': '...', 'Questao_1': '...', ...}
    num_questoes: Número total de questões do gabarito para ordenar as colunas.
    caminho_saida: Caminho absoluto do arquivo a ser salvo (.xlsx ou .csv).
    """
    if not dados:
        raise ValueError("Não há dados de leitura para exportar.")
        
    # Definir e ordenar as colunas de forma explícita
    colunas_questoes = [f"Questao_{i}" for i in range(1, num_questoes + 1)]
    colunas_finais = ["Nome_do_Arquivo"] + colunas_questoes
    
    # Criar o DataFrame garantindo a ordem das colunas
    df = pd.DataFrame(dados)
    
    # Se alguma questão não foi respondida (chave ausente no dict, embora nossa lógica garanta sua presença),
    # o pandas preencherá com NaN. Vamos converter para string vazia ou "Branco"
    df = df.reindex(columns=colunas_finais)
    df = df.fillna("Branco")
    
    # Verificar a extensão para decidir o formato de exportação
    extensao = os.path.splitext(caminho_saida)[1].lower()
    
    # Criar a pasta de destino se não existir
    pasta = os.path.dirname(caminho_saida)
    if pasta and not os.path.exists(pasta):
        os.makedirs(pasta, exist_ok=True)
        
    if extensao == '.xlsx':
        # Exportar para Excel (.xlsx) usando a engine openpyxl (já instalada)
        df.to_excel(caminho_saida, index=False, engine='openpyxl')
    else:
        # Exportar para CSV de forma amigável ao Excel em português (separador ponto-e-vírgula e UTF-8 com BOM)
        df.to_csv(caminho_saida, index=False, sep=';', encoding='utf-8-sig')
        
    print(f"Planilha exportada com sucesso em: {caminho_saida}")
    return caminho_saida



def exportar_resultados_bytes(lista_resultados):
    """
    Wrapper para uso no Streamlit.
    Gera o arquivo XLSX em memória (BytesIO) e o retorna.
    """
    import io
    import pandas as pd
    
    # Flatten dados
    dados = []
    questoes_presentes = set()
    for res in lista_resultados:
        linha = {'Arquivo': res['arquivo']}
        for q, alt in res['respostas'].items():
            linha[q] = alt
            questoes_presentes.add(q)
        dados.append(linha)
        
    df = pd.DataFrame(dados)
    
    # Ordenar colunas
    colunas_ordenadas = ['Arquivo']
    def extrair_numero(nome_coluna):
        try:
            return int(nome_coluna.split('_')[1])
        except:
            return 999
            
    colunas_questoes = sorted(list(questoes_presentes), key=extrair_numero)
    colunas_ordenadas.extend(colunas_questoes)
    df = df[colunas_ordenadas]
    
    # Criar buffer de memória
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Resultados')
    
    buffer.seek(0)
    return buffer.getvalue()
