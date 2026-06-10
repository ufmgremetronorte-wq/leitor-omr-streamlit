import math
import os
from PIL import Image, ImageDraw, ImageFont

def obter_fonte(tamanho, negrito=False):
    """
    Tenta carregar a fonte Arial (padrão no Windows) no tamanho desejado.
    Faz fallback para a fonte padrão do Pillow se falhar.
    """
    try:
        if negrito:
            return ImageFont.truetype("arialbd.ttf", tamanho)
        return ImageFont.truetype("arial.ttf", tamanho)
    except OSError:
        # Tenta carregar a fonte padrão, que não aceita parâmetro de tamanho na versão clássica,
        # mas serve como um fallback seguro que não causa crash.
        return ImageFont.load_default()

def obter_layout_gabarito(num_questoes, tipo_alternativas):
    """
    Calcula e retorna o layout matemático completo da folha de respostas.
    Garante que o gerador e o leitor OMR utilizem exatamente as mesmas coordenadas.
    """
    W = 1200
    H = 1600
    
    # Definir alternativas
    if tipo_alternativas == 'A-D':
        alts = ['A', 'B', 'C', 'D']
    else:
        alts = ['A', 'B', 'C', 'D', 'E']
        
    num_alts = len(alts)
    
    # Determinar colunas com base no número de questões.
    # Mínimo de 2 colunas em TODOS os casos, conforme requisito.
    if num_questoes <= 32:
        num_cols = 2
    elif num_questoes <= 52:
        num_cols = 4
    else:
        num_cols = 4
        
    rows_per_col = math.ceil(num_questoes / num_cols)
    
    # Limites da área útil para as questões
    x_start_util = 150
    x_end_util = 1050
    y_start_util = 280
    y_end_util = 1450
    
    w_util = x_end_util - x_start_util
    h_util = y_end_util - y_start_util
    
    w_col = w_util / num_cols
    
    # Espaçamento vertical entre as linhas de questões
    row_height = min(50, h_util / rows_per_col)
    total_h = (rows_per_col - 1) * row_height
    y_start = y_start_util + (h_util - total_h) / 2
    
    # Espaçamento horizontal entre os centros das bolinhas (alternativas)
    d_bubble = 30
    
    questoes = {}
    
    for q in range(1, num_questoes + 1):
        idx = q - 1
        col = idx // rows_per_col
        row = idx % rows_per_col
        
        # Coordenada X central da coluna atual
        x_col_center = x_start_util + (col + 0.5) * w_col
        
        # Coordenada Y da linha atual
        y_q = y_start + row * row_height
        
        # Deslocamento do grupo de bolinhas ligeiramente para a direita
        # para dar espaço ao número da questão à esquerda.
        width_bubbles = (num_alts - 1) * d_bubble
        x_bubbles_center = x_col_center + 20
        x_start_bubbles = x_bubbles_center - (width_bubbles / 2)
        
        # Posição do texto indicador da questão (ex: "01.")
        x_text = x_start_bubbles - 50
        
        coords = {}
        for a_idx, alt in enumerate(alts):
            x_b = x_start_bubbles + a_idx * d_bubble
            coords[alt] = (int(x_b), int(y_q))
            
        questoes[q] = {
            'texto_pos': (int(x_text), int(y_q)),
            'alternativas': coords,
            'coluna': col,
            'linha': row
        }
        
    return {
        'W': W,
        'H': H,
        'num_cols': num_cols,
        'rows_per_col': rows_per_col,
        'w_col': w_col,
        'y_start_util': y_start_util,
        'y_end_util': y_end_util,
        'alternativas': alts,
        'questoes': questoes
    }

def gerar_imagem_gabarito(num_questoes, tipo_alternativas, caminho_saida):
    """
    Gera a imagem de gabarito e a salva no caminho especificado (PNG ou PDF).
    """
    # Obter o layout matemático
    layout = obter_layout_gabarito(num_questoes, tipo_alternativas)
    W, H = layout['W'], layout['H']
    
    # Criar imagem em branco (RGB)
    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)
    
    # 1. Desenhar Marcas Fiduciais (Quadrados pretos de 50x50 nos 4 cantos, margem de 50px)
    # TL
    draw.rectangle([50, 50, 100, 100], fill="black")
    # TR
    draw.rectangle([W - 100, 50, W - 50, 100], fill="black")
    # BL
    draw.rectangle([50, H - 100, 100, H - 50], fill="black")
    # BR
    draw.rectangle([W - 100, H - 100, W - 50, H - 50], fill="black")
    
    # 2. Desenhar Painel de Identificação do Aluno
    # Retângulo de contorno
    draw.rectangle([150, 110, W - 150, 240], outline="black", width=2)
    
    # Fontes
    font_titulo = obter_fonte(18, negrito=True)
    font_campos = obter_fonte(14, negrito=False)
    font_questoes = obter_fonte(12, negrito=True)
    font_letras = obter_fonte(10, negrito=False)
    
    # Título do Cabeçalho
    titulo_texto = "FOLHA DE RESPOSTAS - LEITOR AUTOMÁTICO OMR"
    # Centralizar título
    try:
        bbox = draw.textbbox((0, 0), titulo_texto, font=font_titulo)
        w_tit = bbox[2] - bbox[0]
        draw.text(((W - w_tit) / 2, 125), titulo_texto, fill="black", font=font_titulo)
    except Exception:
        draw.text((320, 125), titulo_texto, fill="black", font=font_titulo)
        
    # Campos Nome, Data, Turma
    draw.text((170, 165), "NOME DO ALUNO: ___________________________________________________________", fill="black", font=font_campos)
    draw.text((170, 205), "DATA: ____/____/________        |        TURMA: _________________________________", fill="black", font=font_campos)
    
    # 3. Desenhar Linhas Divisórias de Colunas (se houver mais de 1 coluna)
    num_cols = layout['num_cols']
    w_col = layout['w_col']
    if num_cols > 1:
        for c in range(1, num_cols):
            x_div = 150 + c * w_col
            # Desenhar linha divisória tracejada (simulada por pequenos segmentos verticais)
            for y_dashed in range(270, 1480, 15):
                draw.line([x_div, y_dashed, x_div, y_dashed + 7], fill=(200, 200, 200), width=1)
                
    # 4. Desenhar as Questões e Alternativas (Bolinhas)
    r_bubble = 12  # Raio da bolinha
    
    for q, q_data in layout['questoes'].items():
        # Desenhar o número da questão
        x_text, y_text = q_data['texto_pos']
        txt_q = f"{q:02d}."
        
        # Obter altura e largura do texto da questão para centralizar verticalmente
        bbox_q = draw.textbbox((0, 0), txt_q, font=font_questoes)
        w_q = bbox_q[2] - bbox_q[0]
        h_q = bbox_q[3] - bbox_q[1]
        
        draw.text((x_text - w_q, y_text - h_q / 2 - bbox_q[1]), txt_q, fill="black", font=font_questoes)
        
        # Desenhar as bolinhas das alternativas
        for alt, (x_b, y_b) in q_data['alternativas'].items():
            # Círculo externo preto
            draw.ellipse([x_b - r_bubble, y_b - r_bubble, x_b + r_bubble, y_b + r_bubble], outline="black", width=2)
            
            # Letra da alternativa centralizada (cinza claro)
            bbox_a = draw.textbbox((0, 0), alt, font=font_letras)
            w_a = bbox_a[2] - bbox_a[0]
            h_a = bbox_a[3] - bbox_a[1]
            
            draw.text(
                (x_b - w_a / 2 - bbox_a[0], y_b - h_a / 2 - bbox_a[1]),
                alt,
                fill=(120, 120, 120),  # Cinza claro para não interferir no threshold do OMR
                font=font_letras
            )
            
    # Criar pasta de destino se não existir
    pasta = os.path.dirname(caminho_saida)
    if pasta and not os.path.exists(pasta):
        os.makedirs(pasta, exist_ok=True)
        
    # Salvar a imagem conforme a extensão escolhida
    ext = caminho_saida.lower()
    if ext.endswith('.pdf'):
        img.save(caminho_saida, "PDF", resolution=100.0)
    elif ext.endswith('.jpg') or ext.endswith('.jpeg'):
        # JPG com qualidade alta (95) para manter legibilidade das bolinhas
        img.save(caminho_saida, "JPEG", quality=95, optimize=True)
    else:
        img.save(caminho_saida, "PNG")
        
    print(f"Gabarito gerado com sucesso em: {caminho_saida}")

def gerar_gabarito_bytes(num_questoes, tipo_alternativas, formato='jpg'):
    import io
    layout = obter_layout_gabarito(num_questoes, tipo_alternativas)
    W, H = layout['W'], layout['H']
    img = Image.new('RGB', (W, H), 'white')
    draw = ImageDraw.Draw(img)
    draw.rectangle([50, 50, 100, 100], fill='black')
    draw.rectangle([W - 100, 50, W - 50, 100], fill='black')
    draw.rectangle([50, H - 100, 100, H - 50], fill='black')
    draw.rectangle([W - 100, H - 100, W - 50, H - 50], fill='black')
    draw.rectangle([150, 110, W - 150, 240], outline='black', width=2)
    font_titulo = obter_fonte(18, negrito=True)
    font_campos = obter_fonte(14)
    font_questoes = obter_fonte(12, negrito=True)
    font_letras = obter_fonte(10)
    titulo_texto = 'FOLHA DE RESPOSTAS - LEITOR AUTOMATICO OMR'
    try:
        bbox = draw.textbbox((0, 0), titulo_texto, font=font_titulo)
        w_tit = bbox[2] - bbox[0]
        draw.text(((W - w_tit) / 2, 125), titulo_texto, fill='black', font=font_titulo)
    except Exception:
        draw.text((320, 125), titulo_texto, fill='black', font=font_titulo)
    draw.text((170, 165), 'NOME DO ALUNO: ___________________________________________________________', fill='black', font=font_campos)
    draw.text((170, 205), 'DATA: ____/____/________        |        TURMA: _________________________________', fill='black', font=font_campos)
    num_cols = layout['num_cols']
    w_col = layout['w_col']
    if num_cols > 1:
        for c in range(1, num_cols):
            x_div = 150 + c * w_col
            for y_dashed in range(270, 1480, 15):
                draw.line([x_div, y_dashed, x_div, y_dashed + 7], fill=(200, 200, 200), width=1)
    r_bubble = 12
    for q, q_data in layout['questoes'].items():
        x_text, y_text = q_data['texto_pos']
        txt_q = f'{q:02d}.'
        bbox_q = draw.textbbox((0, 0), txt_q, font=font_questoes)
        w_q = bbox_q[2] - bbox_q[0]
        h_q = bbox_q[3] - bbox_q[1]
        draw.text((x_text - w_q, y_text - h_q / 2 - bbox_q[1]), txt_q, fill='black', font=font_questoes)
        for alt, (x_b, y_b) in q_data['alternativas'].items():
            draw.ellipse([x_b - r_bubble, y_b - r_bubble, x_b + r_bubble, y_b + r_bubble], outline='black', width=2)
            bbox_a = draw.textbbox((0, 0), alt, font=font_letras)
            w_a = bbox_a[2] - bbox_a[0]
            h_a = bbox_a[3] - bbox_a[1]
            draw.text((x_b - w_a / 2 - bbox_a[0], y_b - h_a / 2 - bbox_a[1]), alt, fill=(120, 120, 120), font=font_letras)
    buffer = io.BytesIO()
    fmt = formato.lower().strip('.')
    if fmt == 'pdf':
        img.save(buffer, 'PDF', resolution=100.0)
        mime = 'application/pdf'
        ext_out = 'pdf'
    elif fmt in ('jpg', 'jpeg'):
        img.save(buffer, 'JPEG', quality=95, optimize=True)
        mime = 'image/jpeg'
        ext_out = 'jpg'
    else:
        img.save(buffer, 'PNG')
        mime = 'image/png'
        ext_out = 'png'
    buffer.seek(0)
    nome = f'gabarito_{num_questoes}q_{tipo_alternativas}.{ext_out}'
    return buffer.getvalue(), mime, nome
