import json
import textwrap
import urllib.request
import streamlit as st

st.set_page_config(page_title="Football Scoreboard", layout="centered")

st.markdown(
    textwrap.dedent(
        """
        <style>
        h1 {
            margin-bottom: 0.2rem !important;
            padding-bottom: 0.2rem !important;
        }
        div[data-testid="stRadio"] > label {
            display: none !important;
        }
        div[data-testid="stRadio"] {
            margin-top: -0.5rem !important;
            margin-bottom: 0.25rem !important;
        }
        .block-container {
            padding-top: 0.75rem;
            padding-bottom: 1.25rem;
            padding-left: 0.75rem;
            padding-right: 0.75rem;
            max-width: 520px;
        }
        div[data-testid="stMarkdownContainer"] p {
            margin-bottom: 0;
        }
        .scoreboard-list {
            border-top: 1px solid rgba(128, 128, 128, 0.35);
        }
        .game-card {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 10px;
            padding: 5px 0;
            border-bottom: 1px solid rgba(128, 128, 128, 0.35);
            font-size: 0.92rem;
            line-height: 1.2;
        }
        .game-teams {
            flex: 1 1 auto;
            min-width: 0;
        }
        .team-line {
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .game-status {
            font-size: 0.75rem;
            opacity: 0.75;
            margin-top: 1px;
        }
        .game-scores {
            flex: 0 0 auto;
            min-width: 52px;
            text-align: right;
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
        }
        </style>
        """
    ),
    unsafe_allow_html=True,
)

LEAGUES = {
    "College Football": {
        "url": "https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard",
        "caption": "TOP 25 + FAVORITES",
        "favorites": {"Ohio State", "Nebraska"},
        "top_25_only": True,
    },
    "NFL": {
        "url": "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard",
        "caption": "FULL SLATE",
        "favorites": set(),
        "top_25_only": False,
    },
}

st.title("FOOTBALL SCOREBOARD")
league = st.radio(
    "League",
    options=list(LEAGUES.keys()),
    horizontal=True,
    label_visibility="collapsed",
)
config = LEAGUES[league]
st.caption(config["caption"])


@st.cache_data(ttl=60)
def get_scoreboard(url: str):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())


try:
    data = get_scoreboard(config["url"])
except Exception as error:
    st.error(f"Could not retrieve network data: {error}")
    st.stop()

week_num = data.get("week", {}).get("number", "")
season_type = data.get("season", {}).get("type", 2)

is_champ_week = league == "College Football" and any(
    "Championship" in note.get("headline", "")
    for event in data.get("events", [])
    for note in event.get("competitions", [{}])[0].get("notes", [])
)

if season_type == 3:
    st.subheader("Postseason / Bowl Games" if league == "College Football" else "Playoffs")
elif week_num and is_champ_week:
    st.subheader(f"Week {week_num} — Conference Championships")
elif week_num:
    st.subheader(f"Week {week_num}")

events = data.get("events", [])
if not events:
    st.warning("No games found on the active slate.")
    st.stop()

filtered_events = []
for event in sorted(events, key=lambda g: g.get("date", "")):
    competitors = event["competitions"][0]["competitors"]
    away = next(t for t in competitors if t["homeAway"] == "away")
    home = next(t for t in competitors if t["homeAway"] == "home")

    away_name = away["team"]["displayName"]
    home_name = home["team"]["displayName"]

    if config["top_25_only"]:
        away_rank = away.get("curatedRank", {}).get("current", 99)
        home_rank = home.get("curatedRank", {}).get("current", 99)
        is_top_25 = (away_rank <= 25) or (home_rank <= 25)
        is_favorites = away_name in config["favorites"] or home_name in config["favorites"]
        if not (is_top_25 or is_favorites):
            continue
    else:
        away_rank = 99
        home_rank = 99

    filtered_events.append((event, away, home, away_rank, home_rank))

if not filtered_events:
    st.info("No matching games scheduled on this slate.")
else:
    cards_html = ['<div class="scoreboard-list">']
    for event, away, home, away_rank, home_rank in filtered_events:
        away_name = away["team"]["shortDisplayName"] or away["team"]["displayName"]
        home_name = home["team"]["shortDisplayName"] or home["team"]["displayName"]

        state = event["status"]["type"]["state"]
        game_stage = event["status"]["type"].get("detail", "Status unavailable")

        display_away = f"({away_rank}) {away_name}" if away_rank <= 25 else away_name
        display_home = f"({home_rank}) {home_name}" if home_rank <= 25 else home_name

        if state in ("in", "post"):
            score_html = f"{away['score']}<br>{home['score']}"
        else:
            score_html = "<span style='font-size:0.78rem;opacity:0.8;'>Sched</span>"

        card = textwrap.dedent(
            f"""
            <div class="game-card">
                <div class="game-teams">
                    <div class="team-line">{display_away}</div>
                    <div class="team-line">{display_home}</div>
                    <div class="game-status">{game_stage}</div>
                </div>
                <div class="game-scores">{score_html}</div>
            </div>
            """
        ).strip()
        cards_html.append(card)
    cards_html.append("</div>")
    st.markdown("".join(cards_html), unsafe_allow_html=True)