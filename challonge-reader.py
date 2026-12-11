import json
import csv
import os
import sys
from operator import itemgetter

# participation = 1 Punkt
# Swiss round win = 1 Punkt
# Swiss round loss = 0
# Swiss King = Swiss round wins x 2


# Top 8
# rest = +3 Punkte
# 4th = +6 Punkte
# 3rd  = +9 Punkte
# 2nd = +12 Punkte
# 1st = +15 Punkte

# Top 16:
# rest = +3 Punkte
# 5th = +6 Punkte
# 4th = +9 Punkte
# 3rd = +12 Punkte
# 2nd = +15 Punkte
# 1st = +18 Punkte

# first argument is the path to the challonge json export file
with open(sys.argv[1]) as file:
    content = json.load(file)
    max_round = 0
    previous_round = 0
    progressed = False
    swiss_round_winners = []
    participants = []
    max_final_rank = 0
    swiss_monarch = ''

    for data in content["data"]:
        round = data["attributes"]["round"]
        winner_id = data["attributes"]["winner_id"]

        if round > max_round:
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
        participant_id = int(included["id"])
        participant_seed = int(included["attributes"]["seed"] or 0)
        participant_final_rank = int(included["attributes"]["final_rank"] or 0)

        # participation bonus
        participant_bxs_points = 1

        # Swiss King/Queen bonus
        if participant_seed == 1:
            swiss_monarch = name

        participant = {"id": participant_id, "name": name, "seed": participant_seed, "final_rank": participant_final_rank, "bxs_points": participant_bxs_points}
        participants.append(participant)
        
        if name.lower() == "bye".lower():
            participants.remove(participant)

    for participant in participants:
        rank = participant["final_rank"]
        if rank and rank > max_final_rank:
            max_final_rank = rank

    for participant in sorted(participants, key=lambda p: p["final_rank"]):
        wins = swiss_round_winners.count(participant["id"])
        rank = participant["final_rank"]

        # Swiss round win bonus
        participant["bxs_points"] += wins

        # Swiss King/Queen bonus
        if swiss_monarch.lower() in participant["name"].lower():
            participant["bxs_points"] += wins * 2

        if not rank:
            continue

        # Top 16 bonus
        if max_final_rank >= 9:
            if rank == 1:
                participant["bxs_points"] += 18
            elif rank == 2:
                participant["bxs_points"] += 15
            elif rank == 3:
                participant["bxs_points"] += 12
            elif rank == 4:
                participant["bxs_points"] += 9
            elif rank == 5:
                participant["bxs_points"] += 6
            else:
                participant["bxs_points"] += 3
        # Top 8 bonus
        elif max_final_rank >= 5:
            if rank == 1:
                participant["bxs_points"] += 15
            elif rank == 2:
                participant["bxs_points"] += 12
            elif rank == 3:
                participant["bxs_points"] += 9
            elif rank == 4:
                participant["bxs_points"] += 6
            else:
                participant["bxs_points"] += 3
        

if not os.path.exists('bxs_players.csv'):
    for participant in sorted(participants, key=lambda p: p["bxs_points"], reverse=True):
        print(participant["final_rank"], participant["name"], participant["bxs_points"])

    with open('bxs_players.csv', mode='w', newline='') as csv_file:
        fieldnames = ['blader_name', 'bxs_points']
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames, delimiter=';')
        
        writer.writeheader()
        for participant in participants:
            writer.writerow({'blader_name': participant["name"], 'bxs_points': participant["bxs_points"]})
else:
    print('bxs_players.csv already exists')
    existing_players = []

    with open('bxs_players.csv', mode='r', newline='') as csv_file:
        reader = csv.DictReader(csv_file, delimiter=';')

        for row in reader:
            existing_players.append({"name": row['blader_name'], "bxs_points": int(row['bxs_points']) })

    with open('bxs_players.csv', mode='w', newline='') as csv_file:
        fieldnames = ['blader_name', 'bxs_points']
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames, delimiter=';')
        writer.writeheader()
        used_participants = set()

        for participant in participants:
            print(participant["name"], participant["bxs_points"], "pts")

        for existing_player in existing_players:
            print("\nExisting player:", existing_player["name"], "with", existing_player["bxs_points"], "pts")
            found = False
                        
            for participant in participants:
                if participant["name"].lower() == existing_player["name"].lower():
                    print("Take points from ", participant["name"], "?" )
                    take_from_same = input("y/n: ")
                    if take_from_same.lower() == "y":
                        existing_player["bxs_points"] += participant["bxs_points"]
                        used_participants.add(participant["name"].lower())
                        found = True
                        break
                    else:
                        break
            if not found:
                new_points = input("Enter the name of the player to take points from: ")

                for participant in participants:
                    if participant["name"].lower() == new_points.lower():
                        existing_player["bxs_points"] += participant["bxs_points"]
                        used_participants.add(participant["name"].lower())
                        found = True
                        break
            writer.writerow({'blader_name': existing_player["name"], 'bxs_points': existing_player["bxs_points"]})
            print("After update:", existing_player["name"], "with", existing_player["bxs_points"], "pts")

        for participant in participants:
            if participant["name"].lower() not in used_participants:
                print("\nNew tournament player detected:", participant["name"], " with ", participant["bxs_points"], "pts")

                choice = input("Create new player (n) or merge into existing account (m)? ")
                if choice.lower() == "n":
                    existing_players.append({"name": participant["name"], "bxs_points": participant["bxs_points"]})
                    writer.writerow({'blader_name': participant["name"], 'bxs_points': participant["bxs_points"]})
                    print("New player:", participant["name"], "with", participant["bxs_points"], "pts")
                elif choice.lower() == "m":
                    new_points = input("Enter the name of the player to take points from: ")

                    for existing_player in existing_players:
                        if existing_player["name"].lower() == new_points.lower():
                            existing_player["bxs_points"] += participant["bxs_points"]
                            print("Merged", participant["name"], "into", existing_player["name"], "with", participant["bxs_points"], "pts")
                            break
                    writer.writerow({'blader_name': existing_player["name"], 'bxs_points': existing_player["bxs_points"]})
                    print("After update:", existing_player["name"], "with", existing_player["bxs_points"], "pts")