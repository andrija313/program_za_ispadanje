import re
import os
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

TOTAL_PLAYERS = 64
TARGET_SCORE = 11
ROUND_NAMES = {
    64: "Round of 64",
    32: "Round of 32",
    16: "Round of 16",
    8: "Quarterfinals",
    4: "Semifinals",
    2: "Final",
}


def parse_score(score_text):
    match = re.match(r"^\s*(\d+)\s*[/\-]\s*(\d+)\s*$", score_text)
    if not match:
        return None
    a = int(match.group(1))
    b = int(match.group(2))
    if a == b:
        return None
    if a != TARGET_SCORE and b != TARGET_SCORE:
        return None
    if a == TARGET_SCORE and b >= TARGET_SCORE:
        return None
    if b == TARGET_SCORE and a >= TARGET_SCORE:
        return None
    winner = 0 if a == TARGET_SCORE else 1
    return a, b, winner


def escape_pdf_text(text):
    return text.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')


def write_simple_pdf(filename, title, lines):
    width = 595
    height = 842
    text_lines = [title, ""] + lines
    y_start = 790
    leading = 14
    content = ["BT", "/F1 12 Tf", "72 {0} Td".format(y_start)]
    for index, line in enumerate(text_lines):
        safe = escape_pdf_text(line)
        content.append(f"({safe}) Tj")
        if index < len(text_lines) - 1:
            content.append("T*")
    content.append("ET")
    stream = "\n".join(content).encode("utf-8")
    objects = []
    offset = 0

    def add_object(obj_str):
        nonlocal offset
        obj_bytes = obj_str.encode("utf-8")
        objects.append((offset, obj_bytes))
        offset += len(obj_bytes)

    header = b"%PDF-1.4\n"
    offset += len(header)

    add_object("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    add_object("2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
    add_object(
        "3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        "/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
    )
    add_object("4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")
    stream_obj = f"5 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("utf-8") + stream + b"\nendstream\nendobj\n"
    objects.append((offset, stream_obj))
    offset += len(stream_obj)

    xref_lines = [f"0 {len(objects) + 1}", "0000000000 65535 f "]
    for obj_offset, _ in objects:
        xref_lines.append(f"{obj_offset:010d} 00000 n ")
    xref_body = "\n".join(xref_lines).encode("utf-8")
    trailer = (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{offset}\n%%EOF\n"
    ).encode("utf-8")

    with open(filename, "wb") as f:
        f.write(header)
        for _, obj_bytes in objects:
            f.write(obj_bytes)
        f.write(b"xref\n")
        f.write(xref_body)
        f.write(b"\n")
        f.write(trailer)


class Tournament:
    def __init__(self):
        self.reset()

    def reset(self):
        self.players = []
        self.current_players = []
        self.rounds = []
        self.current_round = 0
        self.current_match = 0
        self.winners = []
        self.finished = False

    def load_players(self, players):
        self.players = players
        self.reset()

    def start(self):
        if len(self.players) != TOTAL_PLAYERS:
            raise ValueError(f"Potrebno je unijeti točno {TOTAL_PLAYERS} igrača.")
        self.current_players = list(self.players)
        self.rounds = []
        self.current_round = 1
        self.current_match = 0
        self.winners = []
        self.finished = False
        self.rounds.append([])

    def current_round_name(self):
        return ROUND_NAMES.get(len(self.current_players), f"Runda {self.current_round}")

    def get_current_match(self):
        index = self.current_match * 2
        if index + 1 >= len(self.current_players):
            return None
        return self.current_players[index], self.current_players[index + 1]

    def record_result(self, score_text):
        result = parse_score(score_text)
        if result is None:
            raise ValueError("Unesite rezultat u obliku 11/5 ili 11-5 gdje netko ima 11 bodova.")
        a, b, winner_index = result
        p1, p2 = self.get_current_match()
        winner = p1 if winner_index == 0 else p2
        self.rounds[-1].append({
            "player1": p1,
            "player2": p2,
            "score": f"{a}/{b}",
            "winner": winner,
        })
        self.winners.append(winner)
        self.current_match += 1

        if self.current_match >= len(self.current_players) // 2:
            self.current_players = list(self.winners)
            if len(self.current_players) == 1:
                self.finished = True
                return self.current_players[0]
            self.current_round += 1
            self.current_match = 0
            self.winners = []
            self.rounds.append([])
        return None

    def is_running(self):
        return len(self.current_players) > 0 and not self.finished

    def get_history_lines(self):
        lines = []
        for round_index, matches in enumerate(self.rounds, start=1):
            if not matches:
                continue
            round_name = ROUND_NAMES.get(2 ** (7 - round_index + 1), f"Runda {round_index}")
            lines.append(round_name)
            for match in matches:
                lines.append(
                    f"{match['player1']} vs {match['player2']} {match['score']} -> {match['winner']}"
                )
            lines.append("")
        if self.finished and self.current_players:
            lines.append(f"Pobjednik turnira: {self.current_players[0]}")
        return lines


class TournamentGUI:
    def __init__(self):
        self.tournament = Tournament()
        self.root = tk.Tk()
        self.root.title("Stolnoteniski turnir - knockout faza")
        self.root.geometry("900x720")
        self.root.configure(bg="#f7f7f7")
        self.build_ui()

    def build_ui(self):
        top_frame = tk.Frame(self.root, bg="#f7f7f7")
        top_frame.pack(fill=tk.BOTH, expand=False, padx=12, pady=8)

        left_frame = tk.LabelFrame(top_frame, text="Unesite igrače", bg="#f7f7f7", fg="black")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        self.player_text = scrolledtext.ScrolledText(left_frame, width=40, height=30, bg="white", fg="black", insertbackground="black")
        self.player_text.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        self.player_text.insert(tk.END, "Unesite 64 imena igrača, svaki u novi redak.\n")
        self.player_text.insert(tk.END, "Pritisnite Start turnira kada završite.\n\n")
        for _ in range(TOTAL_PLAYERS):
            self.player_text.insert(tk.END, "\n")

        right_frame = tk.Frame(top_frame, bg="#f7f7f7")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        controls = tk.LabelFrame(right_frame, text="Kontrole turnira", bg="#f7f7f7", fg="black")
        controls.pack(fill=tk.X, padx=8, pady=(0, 8))

        self.start_button = tk.Button(controls, text="Start turnira", command=self.start_tournament)
        self.start_button.pack(side=tk.LEFT, padx=6, pady=8)
        self.reset_button = tk.Button(controls, text="Reset", command=self.reset_tournament)
        self.reset_button.pack(side=tk.LEFT, padx=6, pady=8)
        self.save_button = tk.Button(controls, text="Spremi kao PDF", command=self.save_pdf, state=tk.DISABLED)
        self.save_button.pack(side=tk.LEFT, padx=6, pady=8)

        match_frame = tk.LabelFrame(right_frame, text="Trenutni meč", bg="#f7f7f7", fg="black")
        match_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

        self.round_label = tk.Label(match_frame, text="Runda: -", font=(None, 12, "bold"), bg="#f7f7f7", fg="black")
        self.round_label.pack(anchor=tk.W, padx=10, pady=(10, 4))

        self.match_label = tk.Label(match_frame, text="Meč: -", font=(None, 12), bg="#f7f7f7", fg="black")
        self.match_label.pack(anchor=tk.W, padx=10, pady=(0, 6))

        score_frame = tk.Frame(match_frame, bg="#f7f7f7")
        score_frame.pack(fill=tk.X, padx=10)

        self.left_name_label = tk.Label(score_frame, text="-", width=18, anchor=tk.E, bg="#f7f7f7", fg="black")
        self.left_name_label.pack(side=tk.LEFT, padx=(0, 4))
        tk.Label(score_frame, text="Rezultat (11/5):", bg="#f7f7f7", fg="black").pack(side=tk.LEFT)
        self.score_entry = tk.Entry(score_frame, width=12, bg="white", fg="black", insertbackground="black")
        self.score_entry.pack(side=tk.LEFT, padx=(8, 4))
        self.right_name_label = tk.Label(score_frame, text="-", width=18, anchor=tk.W, bg="#f7f7f7", fg="black")
        self.right_name_label.pack(side=tk.LEFT, padx=(4, 0))
        self.submit_button = tk.Button(score_frame, text="Unesi rezultat", command=self.submit_score, state=tk.DISABLED)
        self.submit_button.pack(side=tk.LEFT, padx=8)

        self.status_label = tk.Label(match_frame, text="Status: Unesi 64 igrača i pokreni turnir.", anchor=tk.W, justify=tk.LEFT, bg="#f7f7f7", fg="black")
        self.status_label.pack(fill=tk.X, padx=10, pady=(10, 10))

        bracket_frame = tk.LabelFrame(right_frame, text="Vizualni ždrijeb", bg="#f7f7f7", fg="black")
        bracket_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))
        self.bracket_canvas = tk.Canvas(bracket_frame, bg="white")
        self.bracket_canvas.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        self.bracket_canvas.bind("<Configure>", lambda event: self.update_bracket_canvas())

        history_frame = tk.LabelFrame(self.root, text="Povijest mečeva", bg="#f7f7f7", fg="black")
        history_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))

        self.history_text = scrolledtext.ScrolledText(history_frame, width=80, height=18, state=tk.DISABLED, bg="white", fg="black", insertbackground="black")
        self.history_text.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

    def start_tournament(self):
        raw_text = self.player_text.get("1.0", tk.END)
        players = [line.strip() for line in raw_text.splitlines() if line.strip()]
        if len(players) != TOTAL_PLAYERS:
            messagebox.showwarning(
                "Neispravan broj igrača",
                f"Potrebno je unijeti točno {TOTAL_PLAYERS} igrača. Trenutno: {len(players)}"
            )
            return
        self.tournament.load_players(players)
        try:
            self.tournament.start()
        except ValueError as exc:
            messagebox.showerror("Greška", str(exc))
            return
        self.save_button.config(state=tk.NORMAL)
        self.submit_button.config(state=tk.NORMAL)
        self.start_button.config(state=tk.DISABLED)
        self.player_text.config(state=tk.DISABLED)
        self.update_match_view()
        self.append_history()
        self.update_bracket_canvas()

    def reset_tournament(self):
        self.tournament.reset()
        self.start_button.config(state=tk.NORMAL)
        self.submit_button.config(state=tk.DISABLED)
        self.save_button.config(state=tk.DISABLED)
        self.player_text.config(state=tk.NORMAL)
        self.player_text.delete("1.0", tk.END)
        self.player_text.insert(tk.END, "Unesite 64 imena igrača, svaki u novi redak.\n")
        self.player_text.insert(tk.END, "Pritisnite Start turnira kada završite.\n\n")
        for _ in range(TOTAL_PLAYERS):
            self.player_text.insert(tk.END, "\n")
        self.round_label.config(text="Runda: -")
        self.match_label.config(text="Meč: -")
        self.left_name_label.config(text="-")
        self.right_name_label.config(text="-")
        self.status_label.config(text="Status: Unesi 64 igrača i pokreni turnir.")
        self.history_text.config(state=tk.NORMAL)
        self.history_text.delete("1.0", tk.END)
        self.history_text.config(state=tk.DISABLED)
        self.score_entry.delete(0, tk.END)
        self.update_bracket_canvas()

    def update_match_view(self):
        if self.tournament.finished:
            self.round_label.config(text="Runda: turnir završen")
            self.match_label.config(text="Meč: -")
            self.left_name_label.config(text="-")
            self.right_name_label.config(text="-")
            self.status_label.config(text=f"Pobjednik turnira: {self.tournament.current_players[0]}")
            self.submit_button.config(state=tk.DISABLED)
            return
        match = self.tournament.get_current_match()
        if match is None:
            self.round_label.config(text="Runda: -")
            self.match_label.config(text="Meč: -")
            self.left_name_label.config(text="-")
            self.right_name_label.config(text="-")
            self.status_label.config(text="Nema aktivnog meča.")
            self.submit_button.config(state=tk.DISABLED)
            return
        self.round_label.config(text=f"Runda: {self.tournament.current_round_name()}")
        self.match_label.config(text=f"Meč: {match[0]} vs {match[1]}")
        self.left_name_label.config(text=match[0])
        self.right_name_label.config(text=match[1])
        self.status_label.config(
            text=f"Unesite rezultat meča. Trenutno {len(self.tournament.current_players)} igrača u natjecanju."
        )
        self.score_entry.focus_set()

    def append_history(self):
        lines = self.tournament.get_history_lines()
        self.history_text.config(state=tk.NORMAL)
        self.history_text.delete("1.0", tk.END)
        self.history_text.insert(tk.END, "\n".join(lines))
        self.history_text.config(state=tk.DISABLED)

    def update_bracket_canvas(self):
        self.bracket_canvas.delete("all")
        width = max(self.bracket_canvas.winfo_width(), 520)
        height = max(self.bracket_canvas.winfo_height(), 420)
        if not self.tournament.players:
            self.bracket_canvas.create_text(
                width // 2,
                height // 2,
                text="Unesite 64 igrača s lijeve strane i pokrenite turnir",
                fill="gray",
                font=("Arial", 11)
            )
            return
        x_gap = (width - 20) / 6
        positions = []
        count = TOTAL_PLAYERS
        for round_index in range(7):
            col = []
            step = height / count
            y = step / 2
            for _ in range(count):
                col.append((int(10 + round_index * x_gap), int(y)))
                y += step
            positions.append(col)
            count //= 2

        names_by_round = [self.tournament.players]
        for matches in self.tournament.rounds:
            names_by_round.append([match["winner"] for match in matches])
        while len(names_by_round) < 7:
            names_by_round.append([""] * len(positions[len(names_by_round)]))

        for round_idx in range(6):
            for i in range(0, len(positions[round_idx]), 2):
                x1, y1 = positions[round_idx][i]
                x2, y2 = positions[round_idx + 1][i // 2]
                self.bracket_canvas.create_line(x1 + 70, y1, x2 - 20, y1, fill="black")
                self.bracket_canvas.create_line(x2 - 20, y1, x2 - 20, y2, fill="black")
                self.bracket_canvas.create_line(x2 - 20, y2, x2, y2, fill="black")

        round_titles = ["64", "32", "16", "8", "4", "2", "1"]
        for round_idx, names in enumerate(names_by_round):
            for i, name in enumerate(names):
                if not name:
                    continue
                x, y = positions[round_idx][i]
                self.bracket_canvas.create_text(x, y, text=name, anchor="w", font=("Arial", 7))
            x_title, _ = positions[round_idx][0]
            self.bracket_canvas.create_text(x_title, 12, text=round_titles[round_idx], anchor="nw", font=("Arial", 9, "bold"))

    def submit_score(self):
        score_text = self.score_entry.get().strip()
        if not score_text:
            messagebox.showwarning("Upozorenje", "Unesite rezultat prije potvrde.")
            return
        try:
            winner = self.tournament.record_result(score_text)
        except ValueError as exc:
            messagebox.showerror("Nevažeći rezultat", str(exc))
            return
        self.score_entry.delete(0, tk.END)
        self.append_history()
        if winner is not None:
            messagebox.showinfo("Kraj turnira", f"Turnir je završen. Pobjednik je: {winner}")
            self.update_match_view()
            return
        self.update_match_view()

    def save_pdf(self):
        if not self.tournament.rounds:
            messagebox.showwarning("Nema rezultata", "Nema dovršenih mečeva za spremanje.")
            return
        filename = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF datoteka", "*.pdf")],
            title="Spremi rezultate kao PDF"
        )
        if not filename:
            return
        lines = [f"Igrač {i+1}: {name}" for i, name in enumerate(self.tournament.players)]
        lines.append("")
        lines.extend(self.tournament.get_history_lines())
        try:
            write_simple_pdf(filename, "Rezultati stolnoteniskog turnira", lines)
            messagebox.showinfo("Spremanje uspješno", f"Rezultati su spremljeni u {os.path.basename(filename)}")
        except Exception as exc:
            messagebox.showerror("Greška pri spremanju", f"Ne mogu spremiti PDF: {exc}")

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = TournamentGUI()
    app.run()
