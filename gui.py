import os
import threading
from tkinter import filedialog, messagebox
import customtkinter as ctk

from generator import gerar_imagem_gabarito
from reader import processar_gabarito, FiduciaisNaoEncontradosException
from exporter import exportar_resultados

class AppOMR(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Configurar Janela Principal
        self.title("Leitor Automático de Gabaritos (OMR) - Visão Computacional")
        self.geometry("900x650")
        self.minsize(800, 550)
        
        # Configurar Aparência Inicial (Dark Mode por Padrão)
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")
        
        # Variáveis de Estado
        self.pasta_scans_caminho = ""
        self.resultados_processamento = []
        self.config_num_questoes = 20
        self.config_tipo_alternativas = "A-E"
        self.processando = False
        
        # Criar a interface
        self._criar_widgets()
        
    def _criar_widgets(self):
        # Configurar Grid de 2 Colunas na janela principal
        self.grid_columnconfigure(0, weight=1) # Painel de Configurações (Esquerda)
        self.grid_columnconfigure(1, weight=2) # Painel de Execução (Direita)
        self.grid_rowconfigure(0, weight=1)
        
        # ==========================================
        # PAINEL DE CONFIGURAÇÃO (ESQUERDO)
        # ==========================================
        self.sidebar_frame = ctk.CTkFrame(self, width=280, corner_radius=15)
        self.sidebar_frame.grid(row=0, column=0, padx=15, pady=15, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(8, weight=1) # Espaçador inferior
        
        # Título do Painel
        self.lbl_config = ctk.CTkLabel(
            self.sidebar_frame, 
            text="Configurações", 
            font=ctk.CTkFont(size=20, weight="bold")
        )
        self.lbl_config.grid(row=0, column=0, padx=20, pady=(20, 20), sticky="w")
        
        # Combobox: Número de Questões
        self.lbl_num_questoes = ctk.CTkLabel(
            self.sidebar_frame, 
            text="Número de Questões:", 
            font=ctk.CTkFont(size=13)
        )
        self.lbl_num_questoes.grid(row=1, column=0, padx=20, pady=(10, 2), sticky="w")
        
        self.combo_num_questoes = ctk.CTkComboBox(
            self.sidebar_frame,
            values=["10", "12", "14", "16", "20", "24", "26", "32", "48", "52"],
            command=self._atualizar_config_num_questoes
        )
        self.combo_num_questoes.grid(row=2, column=0, padx=20, pady=(0, 15), sticky="ew")
        self.combo_num_questoes.set("20") # padrão
        
        # Combobox: Tipo de Alternativas
        self.lbl_tipo_alts = ctk.CTkLabel(
            self.sidebar_frame, 
            text="Formato de Alternativas:", 
            font=ctk.CTkFont(size=13)
        )
        self.lbl_tipo_alts.grid(row=3, column=0, padx=20, pady=(5, 2), sticky="w")
        
        self.combo_tipo_alts = ctk.CTkComboBox(
            self.sidebar_frame,
            values=["A-D", "A-E"],
            command=self._atualizar_config_tipo_alts
        )
        self.combo_tipo_alts.grid(row=4, column=0, padx=20, pady=(0, 20), sticky="ew")
        self.combo_tipo_alts.set("A-E") # padrão
        
        # Divisor visual simples
        self.divider = ctk.CTkFrame(self.sidebar_frame, height=2, fg_color="gray50")
        self.divider.grid(row=5, column=0, padx=20, pady=10, sticky="ew")
        
        # Ação 1: Gerar Folha de Resposta Padrão
        self.lbl_geracao = ctk.CTkLabel(
            self.sidebar_frame, 
            text="1. Preparação", 
            font=ctk.CTkFont(size=15, weight="bold")
        )
        self.lbl_geracao.grid(row=6, column=0, padx=20, pady=(10, 5), sticky="w")
        
        self.btn_gerar_template = ctk.CTkButton(
            self.sidebar_frame,
            text="Gerar Gabarito Padrão",
            command=self._gerar_template,
            fg_color="#1f538d",
            hover_color="#14375e",
            font=ctk.CTkFont(weight="bold")
        )
        self.btn_gerar_template.grid(row=7, column=0, padx=20, pady=(5, 20), sticky="ew")
        
        # Seletor de Aparência (Tema Light/Dark/System) no final da sidebar
        self.lbl_tema = ctk.CTkLabel(
            self.sidebar_frame, 
            text="Tema da Interface:", 
            font=ctk.CTkFont(size=12)
        )
        self.lbl_tema.grid(row=9, column=0, padx=20, pady=(10, 2), sticky="w")
        
        self.combo_tema = ctk.CTkComboBox(
            self.sidebar_frame,
            values=["System", "Dark", "Light"],
            command=self._mudar_tema,
            height=24,
            font=ctk.CTkFont(size=11)
        )
        self.combo_tema.grid(row=10, column=0, padx=20, pady=(0, 20), sticky="ew")
        self.combo_tema.set("Dark")
        
        # ==========================================
        # PAINEL DE EXECUÇÃO (DIREITO)
        # ==========================================
        self.main_frame = ctk.CTkFrame(self, corner_radius=15)
        self.main_frame.grid(row=0, column=1, padx=15, pady=15, sticky="nsew")
        
        # Grid da direita: 5 linhas principais
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(2, weight=1) # Área de Logs expande
        
        # Cabeçalho do painel de execução
        self.lbl_titulo = ctk.CTkLabel(
            self.main_frame,
            text="Processamento OMR em Lote",
            font=ctk.CTkFont(size=22, weight="bold")
        )
        self.lbl_titulo.grid(row=0, column=0, padx=25, pady=(20, 10), sticky="w")
        
        # Frame de Ações de Pasta e Início de Execução
        self.actions_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.actions_frame.grid(row=1, column=0, padx=25, pady=(0, 10), sticky="ew")
        self.actions_frame.grid_columnconfigure(0, weight=1)
        
        # Linha 1 das Ações: Selecionar Pasta
        self.btn_selecionar_pasta = ctk.CTkButton(
            self.actions_frame,
            text="2. Selecionar Pasta de Scans",
            command=self._selecionar_pasta,
            fg_color="#2b2b2b",
            border_color="#565b5e",
            border_width=1,
            hover_color="#3a3a3a",
            width=220
        )
        self.btn_selecionar_pasta.grid(row=0, column=0, padx=(0, 10), pady=5, sticky="w")
        
        self.lbl_status_pasta = ctk.CTkLabel(
            self.actions_frame,
            text="Nenhuma pasta de scans selecionada.",
            font=ctk.CTkFont(slant="italic"),
            text_color="gray60"
        )
        self.lbl_status_pasta.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        
        # Linha 2 das Ações: Processar e Exportar
        self.process_box = ctk.CTkFrame(self.actions_frame, fg_color="transparent")
        self.process_box.grid(row=1, column=0, columnspan=2, pady=(10, 0), sticky="ew")
        
        self.btn_processar = ctk.CTkButton(
            self.process_box,
            text="3. Processar e Corrigir",
            command=self._iniciar_processamento,
            state="disabled",
            fg_color="#2da44e",
            hover_color="#2c974b",
            text_color="white",
            font=ctk.CTkFont(weight="bold"),
            width=200
        )
        self.btn_processar.grid(row=0, column=0, padx=(0, 15), pady=5, sticky="w")
        
        self.btn_exportar = ctk.CTkButton(
            self.process_box,
            text="4. Exportar Planilha",
            command=self._exportar_planilha,
            state="disabled",
            fg_color="#6f42c1",
            hover_color="#5f32b1",
            font=ctk.CTkFont(weight="bold"),
            width=200
        )
        self.btn_exportar.grid(row=0, column=1, padx=0, pady=5, sticky="w")
        
        # Área de Visualização de Log de Texto
        self.lbl_log_title = ctk.CTkLabel(self.main_frame, text="Log de Atividades e Resultados:", font=ctk.CTkFont(weight="bold"))
        self.lbl_log_title.grid(row=3, column=0, padx=25, pady=(10, 2), sticky="w")
        
        self.log_text = ctk.CTkTextbox(
            self.main_frame,
            font=ctk.CTkFont(family="Courier", size=12),
            fg_color="#15171c",
            text_color="#a9b1d6"
        )
        self.log_text.grid(row=4, column=0, padx=25, pady=(0, 15), sticky="nsew")
        
        # Barra de Progresso e Status Textual (no rodapé do painel)
        self.progress_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.progress_frame.grid(row=5, column=0, padx=25, pady=(0, 20), sticky="ew")
        self.progress_frame.grid_columnconfigure(0, weight=1)
        
        self.progress_bar = ctk.CTkProgressBar(self.progress_frame)
        self.progress_bar.grid(row=0, column=0, padx=(0, 15), pady=5, sticky="ew")
        self.progress_bar.set(0.0)
        
        self.lbl_progresso_num = ctk.CTkLabel(self.progress_frame, text="0%", font=ctk.CTkFont(weight="bold"), width=50)
        self.lbl_progresso_num.grid(row=0, column=1, padx=0, pady=5, sticky="e")
        
    # ==========================================
    # MANIPULAÇÃO DE APARÊNCIA E CONFIGURAÇÃO
    # ==========================================
    def _mudar_tema(self, novo_tema):
        ctk.set_appearance_mode(novo_tema)
        
    def _atualizar_config_num_questoes(self, valor):
        self.config_num_questoes = int(valor)
        self.log(f"Configuração alterada: Número de questões definido para {valor}.")
        
    def _atualizar_config_tipo_alts(self, valor):
        self.config_tipo_alternativas = valor
        self.log(f"Configuração alterada: Formato de alternativas definido para {valor}.")
        
    def log(self, mensagem):
        """Adiciona uma mensagem de texto ao console de logs interno."""
        self.log_text.configure(state="normal")
        self.log_text.insert("end", mensagem + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")
        
    # ==========================================
    # LÓGICA DE AÇÕES
    # ==========================================
    def _gerar_template(self):
        """Abre diálogo para salvar e invoca o gerador de folha de respostas."""
        caminho = filedialog.asksaveasfilename(
            parent=self,
            title="Salvar Folha de Respostas Padrão",
            initialfile=f"template_gabarito_{self.config_num_questoes}q_{self.config_tipo_alternativas}",
            defaultextension=".jpg",
            filetypes=[("Imagem JPG", "*.jpg"), ("Imagem PNG", "*.png"), ("Documento PDF", "*.pdf")]
        )
        
        if not caminho:
            return
            
        try:
            gerar_imagem_gabarito(self.config_num_questoes, self.config_tipo_alternativas, caminho)
            self.log(f"[GABARITO] Criado com sucesso: {os.path.basename(caminho)}")
            messagebox.showinfo("Sucesso", f"Folha de respostas gerada com sucesso!\nSalva em:\n{caminho}")
        except Exception as e:
            self.log(f"[ERRO GABARITO] Falha ao criar template: {str(e)}")
            messagebox.showerror("Erro", f"Erro ao gerar a folha de respostas:\n{str(e)}")
            
    def _selecionar_pasta(self):
        """Abre o seletor de diretório para indicar a pasta onde estão os scans."""
        diretorio = filedialog.askdirectory(
            parent=self,
            title="Selecionar Pasta de Provas Escaneadas"
        )
        
        if not diretorio:
            return
            
        self.pasta_scans_caminho = diretorio
        self.lbl_status_pasta.configure(
            text=f"Pasta: ...{os.path.basename(diretorio)}",
            text_color="white"
        )
        self.log(f"[SISTEMA] Pasta de scans definida: {diretorio}")
        self.btn_processar.configure(state="normal")
        self.btn_exportar.configure(state="disabled")
        self.resultados_processamento = []
        self.progress_bar.set(0.0)
        self.lbl_progresso_num.configure(text="0%")
        
    def _iniciar_processamento(self):
        """Prepara e lança a execução do processamento OMR em lote em uma Thread separada."""
        if not self.pasta_scans_caminho or not os.path.exists(self.pasta_scans_caminho):
            messagebox.showerror("Erro", "Por favor, selecione uma pasta de scans válida primeiro.")
            return
            
        self.processando = True
        self.btn_processar.configure(state="disabled")
        self.btn_exportar.configure(state="disabled")
        self.btn_selecionar_pasta.configure(state="disabled")
        self.combo_num_questoes.configure(state="disabled")
        self.combo_tipo_alts.configure(state="disabled")
        self.btn_gerar_template.configure(state="disabled")
        
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self.log("[SISTEMA] Iniciando processamento em lote de imagens...")
        
        # Rodar processamento na thread em background
        threading.Thread(target=self._executar_processamento, daemon=True).start()
        
    def _executar_processamento(self):
        """Varre o diretório selecionado e realiza a leitura das folhas de resposta."""
        try:
            formatos_suportados = ('.png', '.jpg', '.jpeg', '.bmp', '.tiff')
            arquivos = [
                f for f in os.listdir(self.pasta_scans_caminho) 
                if f.lower().endswith(formatos_suportados)
            ]
            
            if not arquivos:
                self.after(0, lambda: self._finalizar_processamento_com_erro("Nenhuma imagem compatível encontrada na pasta selecionada."))
                return
                
            total_arquivos = len(arquivos)
            self.resultados_processamento = []
            sucessos = 0
            erros = 0
            
            # Pasta para imagens de debug do OMR
            diretorio_debug = os.path.join(self.pasta_scans_caminho, "gabaritos_processados")
            
            for idx, arquivo in enumerate(arquivos):
                caminho_imagem = os.path.join(self.pasta_scans_caminho, arquivo)
                self.after(0, lambda a=arquivo: self.log(f"[{idx+1}/{total_arquivos}] Processando '{a}'..."))
                
                try:
                    # Chamar o motor de OMR do reader.py
                    respostas = processar_gabarito(
                        caminho_imagem, 
                        self.config_num_questoes, 
                        self.config_tipo_alternativas,
                        diretorio_debug=diretorio_debug
                    )
                    
                    # Adicionar dados de cabeçalho
                    respostas['Nome_do_Arquivo'] = arquivo
                    self.resultados_processamento.append(respostas)
                    
                    sucessos += 1
                    self.after(0, lambda a=arquivo: self.log(f" -> OK: '{a}' processado com sucesso."))
                    
                except FiduciaisNaoEncontradosException as e:
                    erros += 1
                    self.after(0, lambda a=arquivo, msg=str(e): self.log(f" -> ERRO: '{a}' - {msg}"))
                except Exception as e:
                    erros += 1
                    self.after(0, lambda a=arquivo, err=str(e): self.log(f" -> ERRO FATAL: '{a}' - Falha: {err}"))
                
                # Atualizar progresso na UI principal de forma segura
                progresso = (idx + 1) / total_arquivos
                self.after(0, lambda p=progresso: self._atualizar_progresso_ui(p))
                
            self.after(0, lambda s=sucessos, e=erros: self._finalizar_processamento_sucesso(s, e))
            
        except Exception as e:
            self.after(0, lambda err=str(e): self._finalizar_processamento_com_erro(f"Erro no loop de execução: {err}"))

    def _atualizar_progresso_ui(self, valor):
        self.progress_bar.set(valor)
        self.lbl_progresso_num.configure(text=f"{int(valor * 100)}%")
        
    def _finalizar_processamento_sucesso(self, sucessos, erros):
        self.processando = False
        self.btn_processar.configure(state="normal")
        self.btn_selecionar_pasta.configure(state="normal")
        self.combo_num_questoes.configure(state="normal")
        self.combo_tipo_alts.configure(state="normal")
        self.btn_gerar_template.configure(state="normal")
        
        self.log(f"\n[SISTEMA] Processamento concluído!")
        self.log(f" -> Provas com Sucesso: {sucessos}")
        self.log(f" -> Provas com Erro: {erros}")
        
        if sucessos > 0:
            self.btn_exportar.configure(state="normal")
            self.log(" -> Planilha pronta para exportação.")
            # Pasta de debug informada no log
            self.log(f" -> As imagens de depuração foram salvas em: 'gabaritos_processados'")
            messagebox.showinfo("Concluído", f"Leitura concluída!\nSucessos: {sucessos}\nErros: {erros}\nVocê já pode exportar a planilha.")
        else:
            messagebox.showwarning("Atenção", "Nenhuma imagem foi processada com sucesso. Verifique os logs de erro.")
            
    def _finalizar_processamento_com_erro(self, mensagem):
        self.processando = False
        self.btn_processar.configure(state="normal")
        self.btn_selecionar_pasta.configure(state="normal")
        self.combo_num_questoes.configure(state="normal")
        self.combo_tipo_alts.configure(state="normal")
        self.btn_gerar_template.configure(state="normal")
        
        self.log(f"\n[ERRO CRÍTICO] {mensagem}")
        messagebox.showerror("Erro de Processamento", mensagem)
        
    def _exportar_planilha(self):
        """Exporta os resultados processados para planilha Excel ou arquivo CSV."""
        if not self.resultados_processamento:
            messagebox.showerror("Erro", "Não há resultados para exportar.")
            return
            
        caminho = filedialog.asksaveasfilename(
            parent=self,
            title="Exportar Planilha de Resultados",
            initialfile=f"resultados_leitura_OMR",
            defaultextension=".xlsx",
            filetypes=[("Planilha Excel", "*.xlsx")]
        )
        
        if not caminho:
            return
            
        try:
            exportar_resultados(
                self.resultados_processamento, 
                self.config_num_questoes, 
                caminho
            )
            self.log(f"[EXPORTAÇÃO] Planilha salva com sucesso: {os.path.basename(caminho)}")
            messagebox.showinfo("Sucesso", f"Planilha exportada com sucesso!\nSalva em:\n{caminho}")
        except Exception as e:
            self.log(f"[ERRO EXPORTAÇÃO] Falha ao exportar dados: {str(e)}")
            messagebox.showerror("Erro", f"Erro ao exportar planilha:\n{str(e)}")
            
if __name__ == "__main__":
    app = AppOMR()
    app.mainloop()
