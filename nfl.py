import streamlit as st
import urllib.request
import json
from datetime import date, timedelta

st.set_page_config(page_title="NFL Scoreboard", page_icon="🏈")

@st.cache_data(ttl=60)
def fetch_week_games(start_day, end_day):
    games = {}
    week_number = None
    day = start_day

    while day <= end_day:
        url = (
            "https://"
            "site.api."
            "espn.com"
            "/apis/site/v2/sports/"
            "football/nfl/scoreboard?dates=" + day.strftime("%Y%m%d")
        )
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "application/json"
            }
        )
        try:
            with urllib.request.urlopen(request, timeout=8) as response:
                data = json.loads(response.read())
                for event in data.get("events", []):
                    games[event["id"]] = event
                    if week_number is None:
                        week_number = event.get("week", {}).get("number")
        except Exception as e:
            st.error(f"ESPN connection issue ({day}): {e}")

        day += timedelta(days=1)

    return games, week_number


today = date.today()
monday = today - timedelta(days=today.weekday())

if today.weekday() <= 2:
    start_day = monday - timedelta(days=4)
    end_day = monday
else:
    start_day = monday + timedelta(days=3)
    end_day = monday + timedelta(days=7)

games, week_number = fetch_week_games(start_day, end_day)

col_title, col_btn = st.columns([4, 1])
with col_title:
    st.title(f"🏈 NFL Week {week_number if week_number else ''}")
with col_btn:
    st.write("")
    if st.button("Refresh"):
        st.cache_data.clear()
        st.rerun()

if not games:
    st.warning("No games found.")

for event in sorted(games.values(), key=lambda g: g["date"]):
    competitors = event["competitions"][0]["competitors"]
    away = next(t for t in competitors if t["homeAway"] == "away")
    home = next(t for t in competitors if t["homeAway"] == "home")

    state = event["status"]["type"]["state"]
    game_stage = event["status"]["type"]["detail"]

    away_name = away["team"]["displayName"]
    home_name = home["team"]["displayName"]

    away_record = next(
        (r.get("summary") for r in away.get("records", []) if r.get("name") == "overall"),
        "0-0"
    )
    home_record = next(
        (r.get("summary") for r in home.get("records", []) if r.get("name") == "overall"),
        "0-0"
    )

    if state in ("in", "post"):
        away_score = away["score"]
        home_score = home["score"]

        if state == "post":
            if int(away_score) > int(home_score):
                away_display = f"**{away_score}**"
                home_display = f"{home_score}"
            elif int(home_score) > int(away_score):
                away_display = f"{away_score}"
                home_display = f"**{home_score}**"
            else:
                away_display = f"{away_score}"
                home_display = f"{home_score}"
        else:
            away_display = f"{away_score}"
            home_display = f"{home_score}"
    else:
        away_display = "—"
        home_display = "—"

    away_html = f"<b>{away_score}</b>" if state == "post" and int(away_score) > int(home_score) else away_display
    home_html = f"<b>{home_score}</b>" if state == "post" and int(home_score) > int(away_score) else home_display

    st.markdown(
        f"""
        <div style="max-width: 380px; border: 1px solid rgba(128, 128, 128, 0.35); border-radius: 8px; padding: 10px 14px; margin-bottom: 10px; line-height: 1.4;">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                <div>
                    <div>{away_name} <i>({away_record})</i></div>
                    <div>{home_name} <i>({home_record})</i></div>
                </div>
                <div style="text-align: right; padding-left: 16px;">
                    <div>{away_html}</div>
                    <div>{home_html}</div>
                </div>
            </div>
            <div style="font-size: 0.85em; opacity: 0.75; margin-top: 4px;">Status: {game_stage}</div>
        </div>
        """,
        unsafe_allow_html=True
    )
