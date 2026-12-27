import dearpygui.dearpygui as dpg
import json
import csv
import os
import difflib
import shutil
from file_dialog.fdialog import FileDialog

participants = []
existing_players = []
# merge_choices = {}
json_file_path = None
output_path = os.path.join(f"{os.path.dirname(__file__)}","output")
max_final_rank = 0
PLAYERS_FILE_PATH = os.path.join(os.path.dirname(__file__), "blader-names.csv")


# -------------------------
# LOAD DATA
# -------------------------
def load_data(path):
    global participants, max_final_rank
    participants.clear()

    with open(path) as file:
        content = json.load(file)

    max_round = 0
    progressed = False
    swiss_round_winners = []    
    swiss_monarch = ''


    for data in content["data"]:
        round = data["attributes"]["round"]
        winner_id = data["attributes"]["winner_id"]

        if round > max_round:
            # Calculate maximum Swiss rounds in the tournament
            max_round = round

        if progressed and round == 1:
            break

        if round > 1:
            progressed = True

        swiss_round_winners.append(winner_id)

    for included in content["included"]:
        name = included["attributes"]["name"]

        if " (invitation pending)" in name.lower():
            name = name.replace(" (invitation pending)", "")

        if name.lower() == "bye":
            continue

        pid = int(included["id"])
        seed = int(included["attributes"]["seed"] or 0)
        rank = int(included["attributes"]["final_rank"] or 0)
        topcut = included["attributes"]["states"]["active"] # temporary solution for checking top cut players

        # participation bonus
        pts = 1

        # Swiss King/Queen bonus
        if seed == 1:
            participants.append({
                "id": pid,
                "name": name,
                "final_rank": rank,
                "swiss_monarch": True,
                "bxs_points": pts,
                "topcut": topcut, # temporary solution for checking top cut players
                "tournaments_joined": 1
            })
        else:
            participants.append({
                "id": pid,
                "name": name,
                "final_rank": rank,
                "swiss_monarch": False,
                "bxs_points": pts,
                "topcut": topcut, # temporary solution for checking top cut players
                "tournaments_joined": 1
            })

    for participant in participants:
        # temporary solution for checking top cut players
        if participant["topcut"]:
            if participant["final_rank"] > max_final_rank:
                max_final_rank = participant["final_rank"]
    print(max_final_rank)

    for participant in participants:
        wins = swiss_round_winners.count(participant["id"])
        rank = participant["final_rank"]

        # Swiss round win bonus
        participant["bxs_points"] += wins
        print("BXS Ranking: swiss win", participant["name"], participant["bxs_points"])

        # Swiss King/Queen bonus
        if participant["swiss_monarch"] == True:
            participant["bxs_points"] += wins * 2
            print("BXS Ranking: swiss monarch", participant["name"], participant["bxs_points"])

        if not rank:
            continue

        # Top 16 bonus
        if max_final_rank >= 9:
            if rank == 1:
                participant["bxs_points"] += 18
                print("BXS Ranking: top 1/16", participant["name"], participant["bxs_points"])
            elif rank == 2:
                participant["bxs_points"] += 15
                print("BXS Ranking: top 2/16", participant["name"], participant["bxs_points"])
            elif rank == 3:
                participant["bxs_points"] += 12
                print("BXS Ranking: top 3/16", participant["name"], participant["bxs_points"])
            elif rank == 4:
                participant["bxs_points"] += 9
                print("BXS Ranking: top 4/16", participant["name"], participant["bxs_points"])
            elif rank == 5:
                participant["bxs_points"] += 6
                print("BXS Ranking: top 5/16", participant["name"], participant["bxs_points"])
            elif max_final_rank >= rank > 5:
                participant["bxs_points"] += 3
                print("BXS Ranking: top 9/16", participant["name"], participant["bxs_points"])
        # Top 8 bonus
        elif max_final_rank >= 5:
            if rank == 1:
                participant["bxs_points"] += 15
                print("BXS Ranking: top 1/8", participant["name"], participant["bxs_points"])
            elif rank == 2:
                participant["bxs_points"] += 12
                print("BXS Ranking: top 2/8", participant["name"], participant["bxs_points"])
            elif rank == 3:
                participant["bxs_points"] += 9
                print("BXS Ranking: top 3/8", participant["name"], participant["bxs_points"])
            elif rank == 4:
                participant["bxs_points"] += 6
                print("BXS Ranking: top 4/8", participant["name"], participant["bxs_points"])
            elif max_final_rank >= rank > 4:
                participant["bxs_points"] += 3
                print("BXS Ranking: top 5/8", participant["name"], participant["bxs_points"])
        print("---")

def display_2026_ranking():
    if not os.path.exists(f"{output_path}/bxs_players.csv"):
        print("No existing ranking found. Please generate the CSV first.")
        return
    dpg.delete_item("main_area", children_only=True)
    load_existing(f"{output_path}/bxs_players.csv")
    sorted_players = sorted(existing_players, key=lambda p: (p["bxs_points"], p["tiebreaker_championships"], p["tiebreaker_second_places"], p["tiebreaker_swiss_monarch"], p["tiebreaker_third_places"], p["tiebreaker_top_cut"]), reverse=True)

    with dpg.table(parent="main_area", header_row=True, resizable=True):
        # dpg.add_table_column(label="", width_fixed=True, init_width_or_weight=40)
        dpg.add_table_column(label="Rank", width_fixed=True, init_width_or_weight=30)
        dpg.add_table_column(label="Player", width_fixed=True, init_width_or_weight=150)
        dpg.add_table_column(label="BXS pts.", width_fixed=True, init_width_or_weight=50)
        dpg.add_table_column(label="Championships", width_fixed=True, init_width_or_weight=100)
        dpg.add_table_column(label="2nd place finishes", width_fixed=True, init_width_or_weight=100)
        dpg.add_table_column(label="Swiss Monarch", width_fixed=True, init_width_or_weight=100)
        dpg.add_table_column(label="3rd place finishes", width_fixed=True, init_width_or_weight=100)
        dpg.add_table_column(label="Top cut finishes", width_fixed=True, init_width_or_weight=100)
        dpg.add_table_column(label="Tournaments joined", width_fixed=True, init_width_or_weight=100)

        last_values = None
        rank = 0

        for i, player in enumerate(sorted_players):
            current_values = (
                player["bxs_points"],
                player["tiebreaker_championships"],
                player["tiebreaker_second_places"],
                player["tiebreaker_swiss_monarch"],
                player["tiebreaker_third_places"],
                player["tiebreaker_top_cut"]
            )

            # If different from previous → update rank
            if current_values != last_values:
                rank = i + 1

            last_values = current_values

            with dpg.table_row():
                dpg.add_text(str(rank))
                dpg.add_text(player["name"])
                dpg.add_text(str(player["bxs_points"]))
                dpg.add_text(str(player.get("tiebreaker_championships", 0)))
                dpg.add_text(str(player.get("tiebreaker_second_places", 0)))
                dpg.add_text(str(player.get("tiebreaker_swiss_monarch", 0)))
                dpg.add_text(str(player.get("tiebreaker_third_places", 0)))
                dpg.add_text(str(player.get("tiebreaker_top_cut", 0)))
                dpg.add_text(str(player.get("tournaments_joined", 0)))
        # for i, player in enumerate(sorted_players):
        #     with dpg.table_row():
        #         dpg.add_text(str(i + 1))
        #         dpg.add_text(player["name"])
        #         dpg.add_text(str(player["bxs_points"]))
        #         dpg.add_text(str(player.get("tiebreaker_championships", 0)))
        #         dpg.add_text(str(player.get("tiebreaker_second_places", 0)))
        #         dpg.add_text(str(player.get("tiebreaker_swiss_monarch", 0)))
        #         dpg.add_text(str(player.get("tiebreaker_third_places", 0)))
        #         dpg.add_text(str(player.get("tiebreaker_top_cut", 0)))

def display_selected_tournament_ranking(filename):
    tournament_name = os.path.basename(filename)
    if "2026" in tournament_name:
        tournament_name = "Season 2: " + tournament_name.replace(".csv", "").replace("bxs", " BXS ").replace("2026", "")
    else:
        tournament_name = tournament_name.replace(".csv", "").replace("bxs", " BXS ")
    dpg.delete_item("main_area", children_only=True)
    load_existing(filename)
    sorted_players = sorted(existing_players, key=lambda p: (p["bxs_points"], p["tiebreaker_championships"], p["tiebreaker_second_places"], p["tiebreaker_swiss_monarch"], p["tiebreaker_third_places"], p["tiebreaker_top_cut"], p["tournaments_joined"]), reverse=True)

    dpg.add_text(tournament_name, parent="main_area")
    with dpg.table(parent="main_area", header_row=True, resizable=True):
        dpg.add_table_column(label="Rank", width_fixed=True, init_width_or_weight=30)
        dpg.add_table_column(label="Player", width_fixed=True, init_width_or_weight=150)
        dpg.add_table_column(label="BXS pts.", width_fixed=True, init_width_or_weight=50)
        dpg.add_table_column(label="Championships", width_fixed=True, init_width_or_weight=100)
        dpg.add_table_column(label="2nd place finishes", width_fixed=True, init_width_or_weight=100)
        dpg.add_table_column(label="Swiss Monarch", width_fixed=True, init_width_or_weight=100)
        dpg.add_table_column(label="3rd place finishes", width_fixed=True, init_width_or_weight=100)
        dpg.add_table_column(label="Top cut finishes", width_fixed=True, init_width_or_weight=100)
        dpg.add_table_column(label="Tournaments joined", width_fixed=True, init_width_or_weight=100)

        last_values = None
        rank = 0

        for i, player in enumerate(sorted_players):
            current_values = (
                player["bxs_points"],
                player["tiebreaker_championships"],
                player["tiebreaker_second_places"],
                player["tiebreaker_swiss_monarch"],
                player["tiebreaker_third_places"],
                player["tiebreaker_top_cut"]
            )

            # If different from previous → update rank
            if current_values != last_values:
                rank = i + 1

            last_values = current_values
            
            with dpg.table_row():
                dpg.add_text(str(rank))
                dpg.add_text(player["name"])
                dpg.add_text(str(player["bxs_points"]))
                dpg.add_text(str(player.get("tiebreaker_championships", 0)))
                dpg.add_text(str(player.get("tiebreaker_second_places", 0)))
                dpg.add_text(str(player.get("tiebreaker_swiss_monarch", 0)))
                dpg.add_text(str(player.get("tiebreaker_third_places", 0)))
                dpg.add_text(str(player.get("tiebreaker_top_cut", 0)))
                dpg.add_text(str(player.get("tournaments_joined", 0)))

                
# -------------------------
# FILE SELECT
# -------------------------
def on_json_selected(selected_files):
    global json_file_path
    file = selected_files[0]

    if not file.endswith(".json"):
        print("Please select a JSON file")
        with dpg.group(parent="main_area"):
            dpg.add_text("Please select a JSON file")
        return

    if not selected_files:
        return

    json_file_path = selected_files[0]

    load_data(json_file_path)

    if os.path.exists(f"{output_path}/bxs_players.csv"):
        load_existing(f"{output_path}/bxs_players.csv")
        build_merge_ui()
    else:
        show_generate_button()


def on_csv_selected(selected_files):
    global json_file_path
    file = selected_files[0]

    if not file.endswith(".csv"):
        print("Please select a CSV file")
        with dpg.group(parent="main_area"):
            dpg.add_text("Please select a CSV file")
        return

    if not selected_files:
        return

    json_file_path = selected_files[0]

    display_selected_tournament_ranking(json_file_path)
    

# -------------------------
# LOAD EXISTING
# -------------------------
def load_existing(filename):
    existing_players.clear()

    with open(filename, mode="r") as f:
        reader = csv.DictReader(f, delimiter=";")
        for row in reader:
            existing_players.append({
                "name": row["blader_name"],
                "bxs_points": int(row["bxs_points"]),
                "tiebreaker_championships": int(row["tiebreaker_championships"]),
                "tiebreaker_second_places": int(row["tiebreaker_second_places"]),
                "tiebreaker_swiss_monarch": int(row["tiebreaker_swiss_monarch"]),
                "tiebreaker_third_places": int(row["tiebreaker_third_places"]),
                "tiebreaker_top_cut": int(row["tiebreaker_top_cut"]),
                "tournaments_joined": int(row.get("tournaments_joined") or 0)
            })


# -------------------------
# UI: GENERATE CSV ONLY
# -------------------------
def show_generate_button():
    dpg.delete_item("main_area", children_only=True)

    dpg.add_button(label="Generate CSV", parent="main_area", callback=generate_bxs_csv)


def generate_bxs_csv():
    global max_final_rank
    with open(f"{output_path}/bxs_players.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["blader_name", "bxs_points", "tiebreaker_championships", "tiebreaker_second_places", "tiebreaker_swiss_monarch", "tiebreaker_third_places", "tiebreaker_top_cut", "tournaments_joined"], delimiter=";")
        writer.writeheader()

        for participant in participants:
            # print(participant["name"], participant["final_rank"], participant["swiss_monarch"])
            quantity_championships = 1 if participant["final_rank"] == 1 else 0
            quantity_second_places = 1 if participant["final_rank"] == 2 else 0
            quantity_swiss_monarch = 1 if participant["swiss_monarch"] else 0
            quantity_third_places = 1 if participant["final_rank"] == 3 else 0
            # print(participant["name"], max_final_rank, participant["final_rank"])
            # print((participant["final_rank"] != 0) and (max_final_rank >= participant["final_rank"]))
            quantity_top_cut = 1 if ((participant["final_rank"] != 0) and (max_final_rank >= participant["final_rank"])) else 0
            quantity_tournaments_joined = 1

            writer.writerow({
                "blader_name": participant["name"],
                "bxs_points": participant["bxs_points"],
                "tiebreaker_championships": quantity_championships,
                "tiebreaker_second_places": quantity_second_places,
                "tiebreaker_swiss_monarch": quantity_swiss_monarch,
                "tiebreaker_third_places": quantity_third_places,
                "tiebreaker_top_cut": quantity_top_cut,
                "tournaments_joined": quantity_tournaments_joined
            })
    generate_tournament_csv()
    dpg.delete_item("main_area", children_only=True)

def generate_tournament_csv():
    global max_final_rank
    filename = os.path.basename(json_file_path).replace("json", "csv")
    if os.path.exists(filename):
        print("File already exists")
        return
    with open(f"{output_path}/{filename}", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["blader_name", "bxs_points", "tiebreaker_championships", "tiebreaker_second_places", "tiebreaker_swiss_monarch", "tiebreaker_third_places", "tiebreaker_top_cut"], delimiter=";")
        writer.writeheader()

        for participant in participants:

            quantity_championships = 1 if participant["final_rank"] == 1 else 0
            quantity_second_places = 1 if participant["final_rank"] == 2 else 0
            quantity_swiss_monarch = 1 if participant["swiss_monarch"] else 0
            quantity_third_places = 1 if participant["final_rank"] == 3 else 0
            quantity_top_cut = 1 if (participant["final_rank"] != 0) and (max_final_rank >= participant["final_rank"]) else 0

            writer.writerow({
                "blader_name": participant["name"],
                "bxs_points": participant["bxs_points"],
                "tiebreaker_championships": quantity_championships,
                "tiebreaker_second_places": quantity_second_places,
                "tiebreaker_swiss_monarch": quantity_swiss_monarch,
                "tiebreaker_third_places": quantity_third_places,
                "tiebreaker_top_cut": quantity_top_cut
            })


# -------------------------
# SEARCH FOR SIMILAR NAMES
# -------------------------
def get_similar_names(existing_name, names):
    return sorted(
        names,
        key=lambda x: difflib.SequenceMatcher(None, existing_name.lower(), x.lower()).ratio(),
        reverse=True
    )

def normalize_name(name: str) -> str:
    return " ".join(name.strip().casefold().split())


def load_alias_lookup(filepath: str = PLAYERS_FILE_PATH) -> dict[str, str]:
    """
    Parses lines like:
        CanonicalName;AliasOne;AliasTwo
    Returns a dict mapping normalized name/alias -> CanonicalName.
    """
    lookup: dict[str, str] = {}
    if not os.path.exists(filepath):
        return lookup

    with open(filepath, mode="r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("//"):
                continue
            parts = [p.strip() for p in line.split(";") if p.strip()]
            if not parts:
                continue
            canonical = parts[0]
            for entry in parts:
                lookup[normalize_name(entry)] = canonical

    return lookup


# -------------------------
# UI: MERGE SYSTEM
# -------------------------
def build_merge_ui():
    dpg.delete_item("main_area", children_only=True)

    names = sorted([p["name"] for p in existing_players])

    alias_lookup = load_alias_lookup()
    existing_by_norm = {normalize_name(p["name"]): p["name"] for p in existing_players}

    with dpg.table(
        parent="main_area",
        header_row=True,
        resizable=True,
        borders_innerH=True,
        borders_outerH=True,
        borders_innerV=True,
        borders_outerV=True,
    ):
        dpg.add_table_column(label="Player", width_fixed=True, init_width_or_weight=200)
        dpg.add_table_column(label="Action", width_fixed=True, init_width_or_weight=180)
        dpg.add_table_column(label="Merge Target", width_fixed=True, init_width_or_weight=250)

        for i, participant in enumerate(participants):
            similar_names = get_similar_names(participant["name"], names)
            is_invalid = False

            tag_radio = f"radio_{i}"
            tag_combo = f"combo_{i}"

            if "[JUDGE]" in participant["name"]:
                participant["name"] = participant["name"].replace("[JUDGE]", "").strip()
                print(participant["name"])
            elif " (invitation pending)" in participant["name"]:
                participant["name"] = participant["name"].replace(" (invitation pending)", "").strip()
            elif "[INV]" in participant["name"]:
                participant["name"].replace("[INV]", "").strip()
                print("Skip " + participant["name"])
                is_invalid = True

            norm_participant = normalize_name(participant["name"])
            matched_canonical = alias_lookup.get(norm_participant) or existing_by_norm.get(norm_participant)

            default_action = "Create new player"
            default_target = similar_names[0] if similar_names else ""

            if matched_canonical:
                # 1. Check if canonical name (e.g. "Ivi") exists in existing_players
                target_in_existing = existing_by_norm.get(normalize_name(matched_canonical))

                # 2. If not, check if any alias on that same row exists in existing_players (e.g. "IKKI")
                if not target_in_existing:
                    for alias_norm, canon in alias_lookup.items():
                        if normalize_name(canon) == normalize_name(matched_canonical) and alias_norm in existing_by_norm:
                            target_in_existing = existing_by_norm[alias_norm]
                            break

                if target_in_existing:
                    default_action = "Merge player"
                    default_target = target_in_existing

            if is_invalid:
                default_action = "Skip"

            with dpg.table_row():
                # Column 1: Name
                dpg.add_text(participant["name"])

                # 3. REPLACE YOUR EXISTING RADIO & COMBO LINES WITH THIS:
                dpg.add_radio_button(
                    items=["Create new player", "Merge player", "Skip"],
                    default_value=default_action,
                    tag=tag_radio,
                    callback=toggle_combo,
                    user_data=tag_combo,
                )

                dpg.add_combo(
                    items=names,
                    tag=tag_combo,
                    width=-1,
                    default_value=default_target,
                )
                if default_action != "Merge player":
                    dpg.hide_item(tag_combo)

        dpg.add_button(label="Apply Changes", callback=apply_changes, parent="main_area")


def toggle_combo(sender, app_data, user_data):
    if app_data == "Merge player":
        dpg.show_item(user_data)
    else:
        dpg.hide_item(user_data)


# -------------------------
# APPLY LOGIC
# -------------------------
def apply_changes():
    global max_final_rank
    used = set()

    for i, participant in enumerate(participants):
        choice = dpg.get_value(f"radio_{i}")

        if choice == "Merge player":
            selected_name = dpg.get_value(f"combo_{i}")

            for player in existing_players:
                
                if player["name"] == selected_name:
                    player.setdefault("tiebreaker_championships", 0)
                    player.setdefault("tiebreaker_second_places", 0)
                    player.setdefault("tiebreaker_swiss_monarch", 0)
                    player.setdefault("tiebreaker_third_places", 0)
                    player.setdefault("tiebreaker_top_cut", 0)

                    player["bxs_points"] += participant["bxs_points"]

                    if participant["final_rank"] == 1:
                        player["tiebreaker_championships"] += 1
                    elif participant["final_rank"] == 2:
                        player["tiebreaker_second_places"] += 1
                    elif participant["final_rank"] == 3:
                        player["tiebreaker_third_places"] += 1
                
                    if (participant["final_rank"] != 0) and (max_final_rank >= participant["final_rank"]):
                        player["tiebreaker_top_cut"] += 1

                    if participant["swiss_monarch"]:
                        player["tiebreaker_swiss_monarch"] += 1

                    player["tournaments_joined"] = player.get("tournaments_joined", 0) + 1

                    # used.add(participant["name"])
                    break

        elif choice == "Create new player":
            # used.add(participant["name"])
            existing_players.append({
                "name": participant["name"],
                "bxs_points": participant["bxs_points"],
                "tiebreaker_championships": 1 if participant["final_rank"] == 1 else 0,
                "tiebreaker_second_places": 1 if participant["final_rank"] == 2 else 0,
                "tiebreaker_swiss_monarch": 1 if participant["swiss_monarch"] else 0,
                "tiebreaker_third_places": 1 if participant["final_rank"] == 3 else 0,
                "tiebreaker_top_cut": 1 if (participant["final_rank"] != 0) and (max_final_rank >= participant["final_rank"]) else 0,
                "tournaments_joined": 1
            })
    
    save_csv()
    generate_tournament_csv()
    dpg.delete_item("main_area", children_only=True)

def backup_old_csv():
    if os.path.exists(f"{output_path}/bxs_players.csv"):
        # os.dup("bxs_players.csv", "bxs_players_backup.csv")
        if not os.path.exists(f"{output_path}/bxs_players_backup.csv"):
            with open(f"{output_path}/bxs_players_backup.csv", "x", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=["blader_name", "bxs_points", "tiebreaker_championships", "tiebreaker_second_places", "tiebreaker_swiss_monarch", "tiebreaker_third_places", "tiebreaker_top_cut", "tournaments_joined"], delimiter=";")
                writer.writeheader()

        shutil.copyfile(f"{output_path}/bxs_players.csv", f"{output_path}/bxs_players_backup.csv")
            
        return

def save_csv():
    backup_old_csv()

    with open(f"{output_path}/bxs_players.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["blader_name", "bxs_points", "tiebreaker_championships", "tiebreaker_second_places", "tiebreaker_swiss_monarch", "tiebreaker_third_places", "tiebreaker_top_cut", "tournaments_joined"], delimiter=";")
        writer.writeheader()

        for participant in existing_players:
            writer.writerow({
                "blader_name": participant["name"],
                "bxs_points": participant["bxs_points"],
                "tiebreaker_championships": participant["tiebreaker_championships"],
                "tiebreaker_second_places": participant["tiebreaker_second_places"],
                "tiebreaker_swiss_monarch": participant["tiebreaker_swiss_monarch"],
                "tiebreaker_third_places": participant["tiebreaker_third_places"],
                "tiebreaker_top_cut": participant["tiebreaker_top_cut"],
                "tournaments_joined": participant["tournaments_joined"]
            })
# -------------------------
# MAIN UI
# -------------------------
def main():
    dpg.create_context()

    fd_json = FileDialog(
        callback=on_json_selected,
        show_dir_size=False,
        modal=True,
        allow_drag=False,
        default_path="./",
        width=580,
        tag="fd_json"
    )

    fd_csv = FileDialog(
        callback=on_csv_selected,
        show_dir_size=False,
        modal=True,
        allow_drag=False,
        default_path="./",
        width=580,
        tag="fd_csv"
    )

    with dpg.window(tag="BXS Ranking Tool"):
        with dpg.group(horizontal=True):
            dpg.add_button(label="Select tournament JSON", callback=fd_json.show_file_dialog)
            dpg.add_button(label="Show 2026 Ranking", callback=display_2026_ranking)
            dpg.add_button(label="Select & show tournament ranking", callback=fd_csv.show_file_dialog)
        dpg.add_child_window(tag="main_area", width=-1, height=-1)

    dpg.create_viewport(title="BXS Tool", width=600, height=500)
    dpg.setup_dearpygui()
    dpg.show_viewport()
    dpg.set_primary_window("BXS Ranking Tool", True)
    dpg.start_dearpygui()
    dpg.destroy_context()


if __name__ == "__main__":
    main()