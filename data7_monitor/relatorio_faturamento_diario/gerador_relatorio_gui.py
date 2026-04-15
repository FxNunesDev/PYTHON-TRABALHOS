from __future__ import annotations

import subprocess
import sys
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
SCRIPT_PY = BASE_DIR / "enviar_faturamento_diario.py"
PDF_DIR = BASE_DIR / "saida" / "pdf"
HTML_DIR = BASE_DIR / "saida" / "html"
ENV_PATH = ROOT_DIR / ".env"
LOGO_PATH = Path(r"c:\Users\Usuario\Pictures\REDE SERVICE LOGO NOVA.jpg")
ICON_PATH = BASE_DIR / "assets" / "rede_service.ico"


def carregar_config() -> None:
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH, override=False)


def data_para_argumento(texto: str) -> str:
    return datetime.strptime(texto.strip(), "%d-%m-%Y").strftime("%Y-%m-%d")


def abrir_pasta(caminho: Path) -> None:
    caminho.mkdir(parents=True, exist_ok=True)
    subprocess.Popen(["explorer", str(caminho)])


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Gerador de Relatorios - Rede Service")
        self.root.geometry("780x560")
        self.root.minsize(740, 520)
        self.root.configure(bg="#eef4fb")
        self.root.option_add("*Font", ("Segoe UI", 10))

        if ICON_PATH.exists():
            try:
                self.root.iconbitmap(default=str(ICON_PATH))
            except Exception:
                pass

        self.python_exe = Path(sys.executable)
        if self.python_exe.name.lower() == "pythonw.exe":
            candidato = self.python_exe.with_name("python.exe")
            if candidato.exists():
                self.python_exe = candidato

        self.mode_var = tk.StringVar(value="diario")
        self.date_var = tk.StringVar(value=datetime.now().strftime("%d-%m-%Y"))
        self.send_var = tk.BooleanVar(value=False)
        self.preview_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="Pronto para gerar o relatorio.")

        self._montar_layout()

    def _montar_layout(self) -> None:
        main = ttk.Frame(self.root, padding=18)
        main.pack(fill="both", expand=True)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), foreground="#0f172a", background="#ffffff")
        style.configure("Sub.TLabel", font=("Segoe UI", 10), foreground="#475569", background="#ffffff")
        style.configure("Section.TLabel", font=("Segoe UI", 11, "bold"), foreground="#0f172a", background="#ffffff")
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"))

        hero = ttk.Frame(main, style="Card.TFrame", padding=18)
        hero.pack(fill="x")

        topo = ttk.Frame(hero, style="Card.TFrame")
        topo.pack(fill="x")

        copy = ttk.Frame(topo, style="Card.TFrame")
        copy.pack(side="left", fill="both", expand=True)

        ttk.Label(copy, text="REDE SERVICE", style="Sub.TLabel").pack(anchor="w")
        ttk.Label(copy, text="Gerador de Relatorios", style="Title.TLabel").pack(anchor="w", pady=(4, 4))
        ttk.Label(
            copy,
            text="Escolha a data, o tipo do relatorio e decida se quer apenas gerar ou tambem enviar por email.",
            style="Sub.TLabel",
            wraplength=500,
            justify="left",
        ).pack(anchor="w")

        if LOGO_PATH.exists():
            try:
                from PIL import Image, ImageTk

                imagem = Image.open(LOGO_PATH).resize((92, 92))
                self.logo_img = ImageTk.PhotoImage(imagem)
                ttk.Label(topo, image=self.logo_img, style="Card.TFrame").pack(side="right", padx=(12, 0))
            except Exception:
                pass

        corpo = ttk.Frame(main, padding=(0, 16, 0, 0))
        corpo.pack(fill="both", expand=True)

        esquerda = ttk.Frame(corpo, style="Card.TFrame", padding=18)
        esquerda.pack(side="left", fill="both", expand=True)

        ttk.Label(esquerda, text="Configuracao", style="Section.TLabel").pack(anchor="w")

        linha1 = ttk.Frame(esquerda, style="Card.TFrame")
        linha1.pack(fill="x", pady=(12, 6))
        ttk.Label(linha1, text="Tipo do relatorio", width=18).pack(side="left")
        ttk.Combobox(
            linha1,
            textvariable=self.mode_var,
            values=["diario", "semanal"],
            state="readonly",
            width=18,
        ).pack(side="left")

        linha2 = ttk.Frame(esquerda, style="Card.TFrame")
        linha2.pack(fill="x", pady=6)
        ttk.Label(linha2, text="Data base", width=18).pack(side="left")
        ttk.Entry(linha2, textvariable=self.date_var, width=20).pack(side="left")
        ttk.Label(linha2, text="Formato: DD-MM-AAAA").pack(side="left", padx=(10, 0))

        linha3 = ttk.Frame(esquerda, style="Card.TFrame")
        linha3.pack(fill="x", pady=6)
        ttk.Checkbutton(linha3, text="Abrir preview apos gerar", variable=self.preview_var).pack(anchor="w")
        ttk.Checkbutton(linha3, text="Enviar por email", variable=self.send_var).pack(anchor="w")

        observacao = ttk.Frame(esquerda, style="Card.TFrame")
        observacao.pack(fill="x", pady=(8, 0))
        ttk.Label(
            observacao,
            text="O PDF fica salvo localmente para compartilhamento. No envio por email, segue somente o HTML do relatorio no corpo da mensagem.",
            style="Sub.TLabel",
            wraplength=520,
            justify="left",
        ).pack(anchor="w")

        botoes = ttk.Frame(esquerda, style="Card.TFrame")
        botoes.pack(fill="x", pady=(18, 10))
        ttk.Button(botoes, text="Gerar Relatorio", command=self.gerar, style="Primary.TButton").pack(side="left")
        ttk.Button(botoes, text="Abrir PDFs", command=lambda: abrir_pasta(PDF_DIR)).pack(side="left", padx=8)
        ttk.Button(botoes, text="Abrir HTMLs", command=lambda: abrir_pasta(HTML_DIR)).pack(side="left")

        direita = ttk.Frame(corpo, style="Card.TFrame", padding=18)
        direita.pack(side="right", fill="both", expand=True, padx=(16, 0))

        ttk.Label(direita, text="Como usar", style="Section.TLabel").pack(anchor="w")
        instrucoes = (
            "1. Escolha se o relatorio sera diario ou semanal.\n"
            "2. Informe a data base no formato DD-MM-AAAA.\n"
            "3. Marque se deseja abrir preview ou enviar por email.\n"
            "4. Clique em Gerar Relatorio.\n\n"
            "O PDF sera salvo automaticamente na pasta de saida."
        )
        ttk.Label(direita, text=instrucoes, style="Sub.TLabel", justify="left", wraplength=280).pack(anchor="w", pady=(12, 0))

        rodape = ttk.Frame(main, style="Card.TFrame", padding=(18, 12))
        rodape.pack(fill="x", pady=(16, 0))
        ttk.Label(rodape, textvariable=self.status_var, style="Sub.TLabel").pack(anchor="w")

    def gerar(self) -> None:
        try:
            data_arg = data_para_argumento(self.date_var.get())
        except ValueError:
            messagebox.showerror("Data invalida", "Informe a data no formato DD-MM-AAAA.")
            return

        comando = [
            str(self.python_exe),
            str(SCRIPT_PY),
            "--mode",
            self.mode_var.get(),
            "--layout",
            "cards",
            "--data-ref",
            data_arg,
        ]
        if self.preview_var.get():
            comando.append("--preview")
        if self.send_var.get():
            comando.append("--send-email")

        self.status_var.set("Gerando relatorio, aguarde...")
        self.root.update_idletasks()

        try:
            subprocess.run(comando, check=True, cwd=str(ROOT_DIR))
            self.status_var.set("Relatorio concluido com sucesso.")
            messagebox.showinfo("Concluido", "Relatorio processado com sucesso.")
        except subprocess.CalledProcessError as exc:
            self.status_var.set("Falha ao gerar o relatorio.")
            messagebox.showerror("Erro", f"O processo retornou erro.\n\nCodigo: {exc.returncode}")


def main() -> None:
    carregar_config()
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
