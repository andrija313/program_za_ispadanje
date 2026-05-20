import re

TOTAL_PLAYERS = 64
TARGET_SCORE = 11


def read_player_names():
    print(f"Unesite {TOTAL_PLAYERS} imena igrača.")
    print("Možete unijeti ime i pritisnuti Enter za svakog igrača.")
    players = []
    while len(players) < TOTAL_PLAYERS:
        index = len(players) + 1
        name = input(f"{index}. igrač: ").strip()
        if not name:
            print("Ime ne može biti prazno. Pokušajte ponovo.")
            continue
        players.append(name)
    return players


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


def get_match_result(player1, player2):
    while True:
        score_text = input(f"Rezultat {player1} vs {player2} (npr. 11/5): ")
        parsed = parse_score(score_text)
        if parsed is None:
            print("Nevažeći rezultat. Unesite ponovo u obliku 11/5 ili 11-5.")
            continue
        a, b, winner = parsed
        if winner == 0:
            return player1
        return player2


def play_round(players, round_number):
    print("\n" + "=" * 40)
    print(f"Runda {round_number}: {len(players)} igrača")
    print("=" * 40)
    winners = []
    for i in range(0, len(players), 2):
        p1 = players[i]
        p2 = players[i + 1]
        print(f"Par {i//2 + 1}: {p1} vs {p2}")
        winner = get_match_result(p1, p2)
        print(f"Pobjednik: {winner}\n")
        winners.append(winner)
    return winners


def main():
    print("Program za stolnotenisko natjecanje s 64 igrača - knockout faza")
    print("Svaki meč se igra do 11 bodova. Unesite rezultat u obliku 11/5.")
    players = read_player_names()
    round_number = 1
    while len(players) > 1:
        players = play_round(players, round_number)
        round_number += 1
    print("\n" + "#" * 40)
    print(f"Pobjednik turnira je: {players[0]}")
    print("#" * 40)


if __name__ == "__main__":
    main()
