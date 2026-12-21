import urllib.request
import json
from datetime import date, timedelta

def get_scoreboard(day):
    url = (
        "https://site.api.espn.com/apis/site/v2/sports/"
        "football/nfl/scoreboard?dates=" + day.strftime("%Y%m%d")
    )

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())

today = date.today()
monday = today - timedelta(days=today.weekday())

if today.weekday() <= 2:
    start_day = monday - timedelta(days=4)
    end_day = monday
else:
    start_day = monday + timedelta(days=3)
    end_day = monday + timedelta(days=7)

games = {}
week_number = None
day = start_day

while day <= end_day:
    try:
        data = get_scoreboard(day)

        for event in data.get("events", []):
            games[event["id"]] = event

            if week_number is None:
                week_number = event.get("week", {}).get("number")

    except Exception as error:
        print("Could not retrieve data for", day)
        print(error)

    # FIXED: Moved outside the except block so the date increments every loop
    day += timedelta(days=1)

print()
print("NFL WEEK", week_number if week_number else "")
# print("=" * 41)
# print(f"{'TEAM':<29}{'SCORE':>12}")
# print("-" * 41)
print()

if not games:
    print("No games found. Check your internet connection.")

for event in sorted(games.values(), key=lambda g: g["date"]):
    competitors = event["competitions"][0]["competitors"]

    away = next(
        team for team in competitors
        if team["homeAway"] == "away"
    )

    home = next(
        team for team in competitors
        if team["homeAway"] == "home"
    )

    state = event["status"]["type"]["state"]
    game_stage = event["status"]["type"]["detail"]

    if state in ("in", "post"):
        away_score = away["score"]
        home_score = home["score"]
    else:
        away_score = "Scheduled"
        home_score = "Scheduled"
        # Get away team's record
    away_records = away.get("records", [])
    away_record = next(
        (r.get("summary") for r in away_records
         if r.get("name") == "overall"),
        "Unknown"
    )
    # Get home team's record
    home_records = home.get("records", [])
    home_record = next(
        (r.get("summary") for r in home_records
         if r.get("name") == "overall"),
        "Unknown"
    ) 
    
    print(f"{'TEAM':<29}{'RECORD':>6}{'SCORE':>10}") #Header Line
    print(f"{away['team']['displayName']:<29}{away_record:>6}{away_score:>10}")
    print(f"{home['team']['displayName']:<29}{home_record:>6}{home_score:>10}")
    print(f"   Status: {game_stage}")
    print()

input("Press Enter to close window...")
