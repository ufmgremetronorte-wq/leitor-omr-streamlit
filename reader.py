import cv2
import numpy as np
import math
import os
from generator import obter_layout_gabarito

class FiduciaisNaoEncontradosException(Exception):
    """Exceção lançada quando as 4 marcas de ancoragem não são detectadas."""
    pass

def ordenar_cantos(pts):
    """
    Ordena os 4 cantos detectados na ordem: Topo-Esquerdo (TL), Topo-Direito (TR),
    Baixo-Direito (BR), Baixo-Esquerdo (BL).
    """
    pts = np.array(pts, dtype="float32")
    # Soma dos eixos: TL terá a menor soma, BR terá a maior soma
    s = pts.sum(axis=1)
    # Diferença dos eixos: TR terá a menor diferença (x - y grande), BL terá a maior diferença (y - x grande)
    diff = np.diff(pts, axis=1)
    
    tl = pts[np.argmin(s)]
    br = pts[np.argmax(s)]
    tr = pts[np.argmin(diff)]
    bl = pts[np.argmax(diff)]
    
    return [tl, tr, br, bl]

def detectar_fiduciais(img_gray):
    """
    Detecta as 4 marcas fiduciais pretas e quadradas nos cantos da página.
    Divide a imagem em 4 quadrantes e busca o contorno quadrado preto mais externo/próximo do canto.
    """
    H, W = img_gray.shape
    
    # Binarização invertida (marcas pretas ficam brancas)
    # Usamos threshold adaptativo para lidar com sombras e iluminação irregular
    thresh = cv2.adaptiveThreshold(
        img_gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
        cv2.THRESH_BINARY_INV, 51, 15
    )
    
    # Encontrar todos os contornos externos
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    # Estruturas para armazenar o melhor candidato de cada quadrante
    # O candidato ideal minimiza a distância até o respectivo canto da imagem
    best_candidates = {
        'TL': {'point': None, 'dist': float('inf')}, # Canto (0, 0)
        'TR': {'point': None, 'dist': float('inf')}, # Canto (W, 0)
        'BL': {'point': None, 'dist': float('inf')}, # Canto (0, H)
        'BR': {'point': None, 'dist': float('inf')}  # Canto (W, H)
    }
    
    # Parâmetros de filtro
    # Fiducial ideal no template 1200x1600 tem área de 2500 pixels (50x50).
    # No scan real de outra resolução, o tamanho varia. Definimos uma área mínima baseada na resolução.
    area_minima = (W * H) * 0.0003  # cerca de 576 pixels para 1200x1600
    area_maxima = (W * H) * 0.02    # impede contornos gigantescos
    
    for c in contours:
        area = cv2.contourArea(c)
        if area < area_minima or area > area_maxima:
            continue
            
        x, y, w, h = cv2.boundingRect(c)
        aspect_ratio = float(w) / h
        
        # Filtro de forma: marcas de ancoragem são quadradas
        if not (0.65 <= aspect_ratio <= 1.5):
            continue
            
        # Centro do contorno
        cx = x + w / 2
        cy = y + h / 2
        
        # Classificar por quadrante e calcular distância ao canto correspondente
        if cx < W / 2 and cy < H / 2: # Topo-Esquerdo
            dist = math.sqrt(cx**2 + cy**2)
            if dist < best_candidates['TL']['dist']:
                best_candidates['TL'] = {'point': (cx, cy), 'dist': dist}
                
        elif cx >= W / 2 and cy < H / 2: # Topo-Direito
            dist = math.sqrt((cx - W)**2 + cy**2)
            if dist < best_candidates['TR']['dist']:
                best_candidates['TR'] = {'point': (cx, cy), 'dist': dist}
                
        elif cx < W / 2 and cy >= H / 2: # Baixo-Esquerdo
            dist = math.sqrt(cx**2 + (cy - H)**2)
            if dist < best_candidates['BL']['dist']:
                best_candidates['BL'] = {'point': (cx, cy), 'dist': dist}
                
        elif cx >= W / 2 and cy >= H / 2: # Baixo-Direito
            dist = math.sqrt((cx - W)**2 + (cy - H)**2)
            if dist < best_candidates['BR']['dist']:
                best_candidates['BR'] = {'point': (cx, cy), 'dist': dist}

    # Verificar se encontramos todos os 4 cantos
    pontos = []
    for canto, data in best_candidates.items():
        if data['point'] is None:
            raise FiduciaisNaoEncontradosException(
                f"Marca de ancoragem do canto {canto} não foi encontrada. "
                "Verifique se as marcas pretas quadradas estão visíveis e desobstruídas."
            )
        pontos.append(data['point'])
        
    return ordenar_cantos(pontos)

def alinhar_gabarito(img, cantos):
    """
    Aplica transformação de perspectiva para alinhar o scan nas dimensões ideais de 1200 x 1600.
    """
    src_pts = np.float32(cantos)
    # Coordenadas dos centros das marcas fiduciais no template de 1200x1600
    dst_pts = np.float32([[75, 75], [1125, 75], [1125, 1525], [75, 1525]])
    
    M = cv2.getPerspectiveTransform(src_pts, dst_pts)
    aligned = cv2.warpPerspective(img, M, (1200, 1600))
    return aligned

def analisar_preenchimento(thresh_img, x_b, y_b, r_roi=9):
    """
    Analisa o preenchimento de uma bolinha específica.
    Cria uma máscara circular de raio r_roi no centro (x_b, y_b)
    e conta quantos pixels estão ativos (brancos na binarização invertida).
    """
    # Criamos uma máscara preta do mesmo tamanho da imagem de threshold
    h, w = thresh_img.shape
    mask = np.zeros((h, w), dtype=np.uint8)
    
    # Desenha o círculo preenchido da ROI na máscara
    cv2.circle(mask, (x_b, y_b), r_roi, 255, -1)
    
    # Operação AND para isolar a ROI na imagem binarizada
    roi_bin = cv2.bitwise_and(thresh_img, mask)
    
    # Conta pixels ativos (brancos)
    count = cv2.countNonZero(roi_bin)
    return count

def processar_gabarito(caminho_imagem, num_questoes, tipo_alternativas, diretorio_debug=None):
    """
    Processa um scan de folha de respostas OMR.
    Retorna um dicionário contendo as respostas de cada questão e o status do processamento.
    Também pode gerar uma imagem de debug com as marcações detectadas.
    """
    if not os.path.exists(caminho_imagem):
        raise FileNotFoundError(f"Imagem não encontrada: {caminho_imagem}")
        
    # Carregar imagem
    img = cv2.imread(caminho_imagem)
    if img is None:
        raise ValueError(f"Não foi possível carregar a imagem: {caminho_imagem}")
        
    # Converter para escala de cinza
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # 1. Detectar as marcas fiduciais e alinhar a perspectiva
    cantos = detectar_fiduciais(gray)
    aligned_img = alinhar_gabarito(img, cantos)
    
    # 2. Pré-processamento robusto para capturar tons de cinza (caneta fraca, scan de baixa qualidade)
    gray_aligned = cv2.cvtColor(aligned_img, cv2.COLOR_BGR2GRAY)
    
    # Etapa 2a: CLAHE (Contrast Limited Adaptive Histogram Equalization)
    # Normaliza a iluminação local, eliminando diferenças de claridade entre regiões da página
    # (ex: sombras de dobras, iluminação irregular do scanner)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    gray_eq = clahe.apply(gray_aligned)
    
    # Etapa 2b: Suavização Gaussiana leve para reduzir ruído de digitalização
    # (grão de papel, artefatos JPEG) sem borrar as bolinhas marcadas
    gray_blur = cv2.GaussianBlur(gray_eq, (3, 3), 0)
    
    # Etapa 2c: Threshold Adaptativo Gaussiano invertido
    # Mais sensível a tons de cinza leves pois analisa vizinhanças locais (blockSize=25)
    # A constante C=8 foi reduzida em relação ao padrão para capturar marcas mais claras
    thresh_adaptativo = cv2.adaptiveThreshold(
        gray_blur, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        blockSize=25,  # Vizinhança maior = menos sensibilidade ao ruído de fundo
        C=8            # Valor menor = captura tons de cinza mais claros
    )
    
    # Etapa 2d: Threshold global de Otsu como segunda camada de confirmação
    # Otsu escolhe automaticamente o melhor limiar com base na distribuição dos pixels
    _, thresh_otsu = cv2.threshold(gray_blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    
    # Etapa 2e: Combinar os dois thresholds com OR (considera marcado se QUALQUER método detectar)
    # Isso aumenta a sensibilidade sem aumentar os falsos positivos proporcionalmente
    thresh_combinado = cv2.bitwise_or(thresh_adaptativo, thresh_otsu)
    
    # Etapa 2f: Dilatação morfológica leve para "fechar" marcas esparsas ou pontilhadas
    # Canetas porosas ou marcarões apagadas geram pixels desconectàdos que a dilatação une
    kernel_dilate = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    thresh_aligned = cv2.dilate(thresh_combinado, kernel_dilate, iterations=1)
    
    # Obter o layout matemático ideal das coordenadas das bolinhas
    layout = obter_layout_gabarito(num_questoes, tipo_alternativas)
    respostas = {}
    
    # Imagem de debug para auditoria
    img_debug = aligned_img.copy()
    
    # --- Limiar Mínimo de Preenchimento ---
    # Medição real do ruído de fundo neste pipeline (CLAHE+dilatação):
    #   Bolinhas em BRANCO (sem marcação): 59-80 px ativos por letrinhas internas e arte PDF
    #   Bolinhas MARCADAS com caneta preta:  ~253 px (saturado)
    #   Faixa segura para detecção de marcação cinza/leve: 100-200 px
    # Limiar 100 px equivale a ~39% da ROI (raio 9) - captura canetas fracas sem falso positivo.
    LIMIAR_MINIMO_PREENCHIMENTO = 100
    
    for q, q_data in layout['questoes'].items():
        contagens = {}
        for alt, (x_b, y_b) in q_data['alternativas'].items():
            pixels_ativos = analisar_preenchimento(thresh_aligned, x_b, y_b, r_roi=9)
            contagens[alt] = pixels_ativos
            
        # Ordenar alternativas por quantidade de pixels ativos (decrescente)
        ordenadas = sorted(contagens.items(), key=lambda x: x[1], reverse=True)
        (alt_1, count_1), (alt_2, count_2) = ordenadas[0], ordenadas[1]
        
        resposta_final = "Branco"
        
        # Regras de Decisão OMR
        if count_1 >= LIMIAR_MINIMO_PREENCHIMENTO:
            # Caso o segundo maior preenchimento também seja forte, consideramos marcação dupla (Nula)
            # Definimos que se a segunda maior marcação tiver mais de 60% da área preenchida do limiar mínimo
            # ou estiver muito próxima da primeira, é nula.
            if count_2 >= LIMIAR_MINIMO_PREENCHIMENTO and count_2 > (count_1 * 0.6):
                resposta_final = "Nula"
            else:
                resposta_final = alt_1
                
        respostas[f"Questao_{q}"] = resposta_final
        
        # Desenhar feedbacks visuais na imagem de debug
        for alt, (x_b, y_b) in q_data['alternativas'].items():
            # Desenha círculo azul em volta de todas as bolinhas analisadas
            cv2.circle(img_debug, (x_b, y_b), 12, (255, 0, 0), 1)
            
            # Se for a resposta final detectada, desenha um círculo verde preenchido suave
            if resposta_final == alt:
                cv2.circle(img_debug, (x_b, y_b), 8, (0, 255, 0), -1)
            # Se for nula e esta alternativa foi uma das candidatas fortes, desenha amarelo
            elif resposta_final == "Nula" and contagens[alt] >= LIMIAR_MINIMO_PREENCHIMENTO:
                cv2.circle(img_debug, (x_b, y_b), 8, (0, 255, 255), -1)
                
        # Escrever a resposta detectada ao lado do número da questão na imagem de debug
        x_text, y_text = q_data['texto_pos']
        txt_res = f"({resposta_final})"
        cor_txt = (0, 150, 0) if resposta_final not in ["Branco", "Nula"] else (0, 0, 255)
        if resposta_final == "Nula":
            cor_txt = (0, 180, 180)
        cv2.putText(img_debug, txt_res, (x_text - 50, y_text + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, cor_txt, 1, cv2.LINE_AA)

    # Se um diretório de debug foi especificado, salva a imagem resultante
    if diretorio_debug:
        os.makedirs(diretorio_debug, exist_ok=True)
        nome_arquivo = os.path.basename(caminho_imagem)
        caminho_debug = os.path.join(diretorio_debug, f"debug_{nome_arquivo}")
        cv2.imwrite(caminho_debug, img_debug)
        
    return respostas



def processar_gabarito_bytes(imagem_bytes, num_questoes, tipo_alternativas):
    """
    Wrapper para uso no Streamlit.
    Recebe os bytes da imagem (upload), processa e retorna as respostas e a imagem de debug (bytes).
    """
    import io
    import cv2
    import numpy as np
    
    # Converter bytes para imagem OpenCV
    nparr = np.frombuffer(imagem_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if img is None:
        raise ValueError("Não foi possível decodificar a imagem enviada.")
        
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # 1. Detectar fiduciais e alinhar
    cantos = detectar_fiduciais(gray)
    aligned_img = alinhar_gabarito(img, cantos)
    
    # 2. Pré-processamento
    gray_aligned = cv2.cvtColor(aligned_img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    gray_eq = clahe.apply(gray_aligned)
    gray_blur = cv2.GaussianBlur(gray_eq, (3, 3), 0)
    thresh_adaptativo = cv2.adaptiveThreshold(
        gray_blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 8
    )
    _, thresh_otsu = cv2.threshold(gray_blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    thresh_combinado = cv2.bitwise_or(thresh_adaptativo, thresh_otsu)
    kernel_dilate = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    thresh_aligned = cv2.dilate(thresh_combinado, kernel_dilate, iterations=1)
    
    layout = obter_layout_gabarito(num_questoes, tipo_alternativas)
    respostas = {}
    img_debug = aligned_img.copy()
    
    LIMIAR_MINIMO_PREENCHIMENTO = 100
    
    for q, q_data in layout['questoes'].items():
        contagens = {}
        for alt, (x_b, y_b) in q_data['alternativas'].items():
            pixels_ativos = analisar_preenchimento(thresh_aligned, x_b, y_b, r_roi=9)
            contagens[alt] = pixels_ativos
            
        ordenadas = sorted(contagens.items(), key=lambda x: x[1], reverse=True)
        (alt_1, count_1), (alt_2, count_2) = ordenadas[0], ordenadas[1]
        
        resposta_final = "Branco"
        if count_1 >= LIMIAR_MINIMO_PREENCHIMENTO:
            if count_2 >= LIMIAR_MINIMO_PREENCHIMENTO and count_2 > (count_1 * 0.6):
                resposta_final = "Nula"
            else:
                resposta_final = alt_1
                
        respostas[f"Questao_{q}"] = resposta_final
        
        for alt, (x_b, y_b) in q_data['alternativas'].items():
            cv2.circle(img_debug, (x_b, y_b), 12, (255, 0, 0), 1)
            if resposta_final == alt:
                cv2.circle(img_debug, (x_b, y_b), 8, (0, 255, 0), -1)
            elif resposta_final == "Nula" and contagens[alt] >= LIMIAR_MINIMO_PREENCHIMENTO:
                cv2.circle(img_debug, (x_b, y_b), 8, (0, 255, 255), -1)
                
        x_text, y_text = q_data['texto_pos']
        txt_res = f"({resposta_final})"
        cor_txt = (0, 150, 0) if resposta_final not in ["Branco", "Nula"] else (0, 0, 255)
        if resposta_final == "Nula":
            cor_txt = (0, 180, 180)
        cv2.putText(img_debug, txt_res, (x_text - 50, y_text + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, cor_txt, 1, cv2.LINE_AA)
        
    # Converter img_debug para bytes JPG
    is_success, buffer = cv2.imencode(".jpg", img_debug, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
    img_debug_bytes = buffer.tobytes() if is_success else None
    
    return respostas, img_debug_bytes
