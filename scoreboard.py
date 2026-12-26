import json
import textwrap
import urllib.request
import streamlit as st

st.set_page_config(page_title="Football Scoreboard", layout="centered")

st.markdown(
    textwrap.dedent(
        """
        <style>
        .block-container {
            padding-top: 0.75rem;
            padding-bottom: 1.25rem;
            padding-left: 0.75rem;
            padding-right: 0.75rem;
            max-width: 520px;
        }
        div[data-testid="stVerticalBlock"] {
            gap: 0.25rem !important;
        }
        div[data-testid="stHeadingWithActionElements"] {
            margin-bottom: 0 !important;
            padding-bottom: 0 !important;
        }
        h1 {
            margin: 0 !important;
            padding: 0 !important;
            line-height: 1.05 !important;
        }
        div[data-testid="stRadio"] {
            margin-top: 0 !important;
            margin-bottom: 0.2rem !important;
        }
        div[data-testid="stRadio"] > label {
            display: none !important;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] label p {
            font-size: 1.1rem !important;
            font-weight: 600 !important;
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
            padding: 6px 0;
            border-bottom: 1px solid rgba(128, 128, 128, 0.35);
            font-size: 0.94rem;
            line-height: 1.25;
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
        .team-record {
            font-size: 0.78rem;
            opacity: 0.72;
            margin-left: 4px;
            font-weight: 400;
        }
        .game-status {
            font-size: 0.75rem;
            opacity: 0.75;
            margin-top: 2px;
        }
        .game-scores {
            flex: 0 0 auto;
            min-width: 54px;
            text-align: right;
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
            line-height: 1.25;
        }
        .winner {
            font-weight: 700;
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


def get_record(team_entry: dict) -> str:
    records = team_entry.get("records") or []
    for rec in records:
        if rec.get("type") == "total" or rec.get("name") in ("overall", "All Games"):
            return rec.get("summary", "")
    return records[0].get("summary", "") if records else ""


def parse_score(val) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return -1.0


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

        away_rec = get_record(away)
        home_rec = get_record(home)

        state = event["status"]["type"]["state"]
        game_stage = event["status"]["type"].get("detail", "Status unavailable")

        away_label = f"({away_rank}) {away_name}" if away_rank <= 25 else away_name
        home_label = f"({home_rank}) {home_name}" if home_rank <= 25 else home_name

        away_score_raw = away.get("score", "")
        home_score_raw = home.get("score", "")
        away_num = parse_score(away_score_raw)
        home_num = parse_score(home_score_raw)

        away_won = state in ("in", "post") and away_num > home_num
        home_won = state in ("in", "post") and home_num > away_num

        away_team_html = (
            f'<span class="team-line{" winner" if away_won else ""}">'
            f'{away_label}'
            f'{f"<span class=team-record>({away_rec})</span>" if away_rec else ""}'
            f"</span>"
        )
        home_team_html = (
            f'<span class="team-line{" winner" if home_won else ""}">'
            f'{home_label}'
            f'{f"<span class=team-record>({home_rec})</span>" if home_rec else ""}'
            f"</span>"
        )

        if state in ("in", "post"):
            away_score_html = f'<span class="{"winner" if away_won else ""}">{away_score_raw}</span>'
            home_score_html = f'<span class="{"winner" if home_won else ""}">{home_score_raw}</span>'
            score_html = f"{away_score_html}<br>{home_score_html}"
        else:
            score_html = "<span style='font-size:0.78rem;opacity:0.8;'>Sched</span>"

        card = textwrap.dedent(
            f"""
            <div class="game-card">
                <div class="game-teams">
                    {away_team_html}
                    {home_team_html}
                    <div class="game-status">{game_stage}</div>
                </div>
                <div class="game-scores">{score_html}</div>
            </div>
            """
        ).strip()
        cards_html.append(card)
    cards_html.append("</div>")
    st.markdown("".join(cards_html), unsafe_allow_html=True)