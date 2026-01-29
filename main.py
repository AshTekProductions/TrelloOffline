import json
import tkinter as tk
from dataclasses import dataclass, asdict
from pathlib import Path
from tkinter import messagebox

DATA_FILE = Path(__file__).with_name("board_data.json")
DEFAULT_COLUMNS = ["To Do", "Doing", "Done"]


@dataclass
class Card:
    title: str
    description: str = ""


class BoardApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Offline Trello Board")
        self.columns = DEFAULT_COLUMNS.copy()
        self.board = {column: [] for column in self.columns}

        self._load_board()
        self._build_ui()
        self._refresh_lists()

    def _build_ui(self) -> None:
        header = tk.Frame(self.root)
        header.pack(fill=tk.X, padx=12, pady=10)

        title = tk.Label(
            header,
            text="Offline Trello Board",
            font=("Helvetica", 18, "bold"),
        )
        title.pack(side=tk.LEFT)

        button_row = tk.Frame(self.root)
        button_row.pack(fill=tk.X, padx=12)

        add_button = tk.Button(button_row, text="Add Card", command=self._open_add_dialog)
        add_button.pack(side=tk.LEFT)

        save_button = tk.Button(button_row, text="Save", command=self._save_board)
        save_button.pack(side=tk.LEFT, padx=6)

        move_left = tk.Button(button_row, text="Move Left", command=self._move_left)
        move_left.pack(side=tk.LEFT, padx=6)

        move_right = tk.Button(button_row, text="Move Right", command=self._move_right)
        move_right.pack(side=tk.LEFT, padx=6)

        delete_button = tk.Button(button_row, text="Delete", command=self._delete_card)
        delete_button.pack(side=tk.LEFT, padx=6)

        board_frame = tk.Frame(self.root)
        board_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        self.listboxes = {}
        for column in self.columns:
            column_frame = tk.Frame(board_frame, borderwidth=1, relief=tk.RIDGE)
            column_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6)

            label = tk.Label(column_frame, text=column, font=("Helvetica", 14, "bold"))
            label.pack(pady=(8, 4))

            listbox = tk.Listbox(column_frame, height=12)
            listbox.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))
            listbox.bind("<<ListboxSelect>>", self._on_select)
            listbox.bind("<Double-Button-1>", self._open_details)

            self.listboxes[column] = listbox

        self.status_var = tk.StringVar(value="Ready")
        status = tk.Label(
            self.root,
            textvariable=self.status_var,
            anchor="w",
            relief=tk.SUNKEN,
        )
        status.pack(fill=tk.X)

    def _set_status(self, message: str) -> None:
        self.status_var.set(message)

    def _refresh_lists(self) -> None:
        for column, listbox in self.listboxes.items():
            listbox.delete(0, tk.END)
            for card in self.board[column]:
                listbox.insert(tk.END, card.title)

    def _on_select(self, event: tk.Event) -> None:
        listbox = event.widget
        selection = listbox.curselection()
        if selection:
            self._set_status(f"Selected: {listbox.get(selection[0])}")

    def _open_add_dialog(self) -> None:
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Card")
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="Title").pack(anchor="w", padx=10, pady=(10, 0))
        title_entry = tk.Entry(dialog, width=40)
        title_entry.pack(padx=10)

        tk.Label(dialog, text="Description").pack(anchor="w", padx=10, pady=(10, 0))
        description_entry = tk.Text(dialog, width=40, height=6)
        description_entry.pack(padx=10, pady=(0, 10))

        column_var = tk.StringVar(value=self.columns[0])
        tk.Label(dialog, text="Column").pack(anchor="w", padx=10)
        column_menu = tk.OptionMenu(dialog, column_var, *self.columns)
        column_menu.pack(padx=10, pady=(0, 10), fill=tk.X)

        def add_card() -> None:
            title = title_entry.get().strip()
            description = description_entry.get("1.0", tk.END).strip()
            if not title:
                messagebox.showwarning("Missing title", "Please enter a title.")
                return
            card = Card(title=title, description=description)
            self.board[column_var.get()].append(card)
            self._refresh_lists()
            self._set_status(f"Added '{title}'")
            dialog.destroy()

        button_row = tk.Frame(dialog)
        button_row.pack(pady=(0, 10))

        tk.Button(button_row, text="Add", command=add_card).pack(side=tk.LEFT, padx=5)
        tk.Button(button_row, text="Cancel", command=dialog.destroy).pack(side=tk.LEFT, padx=5)

    def _get_selected_card(self) -> tuple[str, int] | None:
        for column, listbox in self.listboxes.items():
            selection = listbox.curselection()
            if selection:
                return column, selection[0]
        return None

    def _move_card(self, direction: int) -> None:
        selected = self._get_selected_card()
        if not selected:
            messagebox.showinfo("No selection", "Select a card to move.")
            return

        column, index = selected
        current_idx = self.columns.index(column)
        target_idx = current_idx + direction
        if target_idx < 0 or target_idx >= len(self.columns):
            return

        card = self.board[column].pop(index)
        target_column = self.columns[target_idx]
        self.board[target_column].append(card)
        self._refresh_lists()
        self._set_status(f"Moved '{card.title}' to {target_column}")

    def _move_left(self) -> None:
        self._move_card(-1)

    def _move_right(self) -> None:
        self._move_card(1)

    def _delete_card(self) -> None:
        selected = self._get_selected_card()
        if not selected:
            messagebox.showinfo("No selection", "Select a card to delete.")
            return
        column, index = selected
        card = self.board[column].pop(index)
        self._refresh_lists()
        self._set_status(f"Deleted '{card.title}'")

    def _open_details(self, event: tk.Event) -> None:
        listbox = event.widget
        selection = listbox.curselection()
        if not selection:
            return
        title = listbox.get(selection[0])
        column = next(
            column for column, lb in self.listboxes.items() if lb is listbox
        )
        card = self.board[column][selection[0]]

        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text=card.title, font=("Helvetica", 14, "bold")).pack(
            anchor="w", padx=10, pady=(10, 4)
        )
        description = card.description or "No description provided."
        tk.Label(dialog, text=description, justify=tk.LEFT, wraplength=320).pack(
            anchor="w", padx=10, pady=(0, 10)
        )

        tk.Button(dialog, text="Close", command=dialog.destroy).pack(pady=(0, 10))

    def _load_board(self) -> None:
        if not DATA_FILE.exists():
            return
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            messagebox.showwarning(
                "Load error", "Could not read saved board data."
            )
            return

        self.board = {column: [] for column in self.columns}
        for column, cards in data.items():
            if column not in self.board:
                continue
            self.board[column] = [Card(**card) for card in cards]

    def _save_board(self) -> None:
        data = {
            column: [asdict(card) for card in cards]
            for column, cards in self.board.items()
        }
        DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
        self._set_status("Board saved")


def main() -> None:
    root = tk.Tk()
    root.geometry("900x500")
    app = BoardApp(root)
    root.protocol("WM_DELETE_WINDOW", app._save_board)
    root.mainloop()


if __name__ == "__main__":
    main()