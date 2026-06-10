import sys
from gui import AppOMR

def main():
    try:
        app = AppOMR()
        app.mainloop()
    except Exception as e:
        print(f"Erro fatal ao iniciar a aplicação: {str(e)}", file=sys.stderr)
        input("Pressione Enter para sair...")

if __name__ == "__main__":
    main()
