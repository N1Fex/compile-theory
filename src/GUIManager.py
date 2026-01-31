import tkinter as tk
from tkinter import ttk, messagebox

from src.translator.CSharpToJavaTranslator import CSharpToJavaTranslator


class GUIManager:
    def __init__(self, root):
        self.root = root
        self.root.title("Транслятор (C# -> Java)")
        self.root.geometry("1200x700")
        self.root.minsize(900, 550)

        self.direction_csharp_to_java = True
        self._build_ui()
        self.update_func_l = None
        self.update_func_r = None

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=20)
        main.pack(fill=tk.BOTH, expand=True)

        # Заголовок
        self.title = ttk.Label(main, text="C# ---> Java", font=("Segoe UI", 22, "bold"), foreground="#2c3e50")
        self.title.pack(pady=(0, 15))

        # Кнопки
        btns = ttk.Frame(main)
        btns.pack(pady=(0, 20))

        self.translate_btn = ttk.Button(btns, text="Перевести", style="Big.TButton", command=self.translate_click)
        self.translate_btn.pack(side=tk.LEFT, padx=(0, 15))
        ttk.Button(btns, text="Очистить всё", command=self.clear).pack(side=tk.LEFT)

        # Стиль
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Big.TButton", font=("Segoe UI", 12, "bold"), padding=10)
        style.map("Big.TButton", background=[("active", "#27ae60")])

        # Контейнер Для полей
        container = ttk.Frame(main)
        container.pack(fill=tk.BOTH, expand=True)
        container.grid_columnconfigure(0, weight=1)
        container.grid_columnconfigure(1, weight=1)
        container.grid_rowconfigure(0, weight=1)

        # Две колонки
        self.left, func1 = self._make_column(container, "C#", "#3498db")
        self.right, func2 = self._make_column(container, "Java", "#27ae60", True)

        self.left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

    def _make_column(self, parent, lang, color, block_edit=False):
        frame = ttk.Frame(parent)

        # Верхняя панель: название языка + контейнер для текста и номеров
        top_frame = ttk.Frame(frame)
        top_frame.pack(fill=tk.BOTH, expand=True)

        lbl = ttk.Label(frame, text=lang, font=("Segoe UI", 13, "bold"))
        lbl.pack(anchor="w", pady=(0, 5))

        # Фрейм для номеров строк и основного текста
        text_frame = ttk.Frame(top_frame)
        text_frame.pack(fill=tk.BOTH, expand=True)

        # Виджет с номерами строк
        line_numbers = tk.Text(
            text_frame,
            width=4,
            padx=8,
            pady=12,
            takefocus=0,
            state="disabled",
            background="#f4f4f4",
            foreground="#7f8c8d",
            font=("Consolas", 11),
            cursor="arrow",
            highlightthickness=0,
            borderwidth=0,
            wrap=tk.NONE
        )
        line_numbers.pack(side=tk.LEFT, fill=tk.Y)

        def tab_pressed(event: tk.Event) -> str:
            text.insert("insert", " " * 4)
            return "break"


        # Основной текст
        text = tk.Text(
            text_frame,
            wrap=tk.NONE,
            font=("Consolas", 11),
            undo=True,
            padx=12,
            pady=12,
            highlightthickness=2,
            highlightcolor=color
        )
        text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Скроллбары
        sy = ttk.Scrollbar(text_frame, orient=tk.VERTICAL)
        sx = ttk.Scrollbar(text_frame, orient=tk.HORIZONTAL, command=text.xview)

        text.config(
            yscrollcommand=sy.set,
            xscrollcommand=sx.set
        )

        def on_scrollbar(*args):
            text.yview(*args)
            line_numbers.yview(*args)

        sy.config(command=on_scrollbar)
        sy.pack(side=tk.RIGHT, fill=tk.Y)
        sx.pack(side=tk.BOTTOM, fill=tk.X)

        def on_text_scroll(*args):
            line_numbers.yview_moveto(args[0])

        text.config(yscrollcommand=lambda f, l: (sy.set(f, l), on_text_scroll(f, l)))

        def update_line_numbers(event=None):
            line_numbers.config(state="normal")
            line_numbers.delete("1.0", tk.END)

            line_count = int(text.index("end-1c").split('.')[0])
            if line_count == 0:
                line_count = 1

            numbers = "\n".join(str(i) for i in range(1, line_count + 1))
            line_numbers.insert("1.0", numbers)

            line_numbers.tag_configure("right", justify="right")
            line_numbers.tag_add("right", "1.0", "end")

            line_numbers.config(state="disabled")

            # Синхронизируем видимую область
            line_numbers.yview_moveto(text.yview()[0])

        text.bind("<KeyRelease>", update_line_numbers)
        text.bind("<MouseWheel>", update_line_numbers)
        text.bind("<Button-4>", update_line_numbers)  # Linux
        text.bind("<Button-5>", update_line_numbers)  # Linux
        text.bind("<ButtonRelease-1>", update_line_numbers)  # после вставки/удаления мышкой
        text.bind("<<Change>>", update_line_numbers)
        text.bind("<Configure>", update_line_numbers)  # изменение размера
        text.bind("<Tab>", tab_pressed)

        update_line_numbers()

        if block_edit:
            text.config(state="disabled")

        frame.label = lbl
        frame.text = text
        frame.line_numbers = line_numbers

        def func2():
            print("Hello")

        return frame, func2

    def translate_click(self):
        code = self.left.text.get("1.0", tk.END).strip()
        if not code:
            messagebox.showwarning("Пусто", "Вы не вставили код!")
            return
        result = self.translate(code)
        self.right.text.config(state="normal")
        self.right.text.delete("1.0", tk.END)
        self.right.text.insert("1.0", result)
        self.right.text.config(state="disabled")

    def translate(self, code: str) -> str:
        try:
            translator = CSharpToJavaTranslator(code)
            res = translator.translate()
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
            raise e
        return res



    def clear(self):
        self.left.text.delete(1.0, tk.END)
        self.right.text.config(state="normal")
        self.right.text.delete("1.0", tk.END)
        self.right.text.config(state="disabled")


if __name__ == "__main__":
    root = tk.Tk()
    app = GUIManager(root)
    root.mainloop()