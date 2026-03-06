import base64
import glob
import os
import random
import time

import streamlit as st

st.set_page_config(page_title="Memory Match! v4", page_icon="🃏", layout="wide")

# ── Constants ────────────────────────────────────────────────────────────────
ICONS_DIR  = os.path.join(os.path.dirname(__file__), "icons")
ALL_ICONS  = sorted(glob.glob(os.path.join(ICONS_DIR, "*.png")))   # 32 available

ROWS, COLS    = 5, 6
TOTAL         = ROWS * COLS   # 30 cards  (15 pairs)
PLAYER_COLORS = ["#FF6B6B", "#4ECDC4", "#FFE66D"]   # red · teal · yellow


# ── Image helper (cached so each file is read once per session) ──────────────
@st.cache_data
def _img_b64(path: str) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def card_face_html(img_path: str, matched: bool = False) -> str:
    """Return an HTML snippet that renders the icon as a styled card face."""
    b64          = _img_b64(img_path)
    border_color = "#a3d9a5" if matched else "#7aadff"
    bg_color     = "#e8ffe8" if matched else "#dce8ff"
    overlay      = (
        "<div style='position:absolute;top:4px;right:7px;"
        "font-size:1.1rem;'>✅</div>"
        if matched else ""
    )
    return (
        f"<div style='"
        f"position:relative;"
        f"border:3px solid {border_color};"
        f"border-radius:14px;"
        f"background:{bg_color};"
        f"height:7.4rem;"
        f"display:flex;align-items:center;justify-content:center;"
        f"overflow:hidden;'>"
        f"{overlay}"
        f"<img src='data:image/png;base64,{b64}' "
        f"style='max-height:6.6rem;max-width:100%;border-radius:10px;object-fit:contain;'/>"
        f"</div>"
    )


# ── Game initialisation ──────────────────────────────────────────────────────
def init_game():
    # Pick 15 unique icons at random for this game
    icon_pool = random.sample(ALL_ICONS, 15)
    deck      = icon_pool * 2
    random.shuffle(deck)

    n         = st.session_state.get("num_players", 1)
    timer_on  = st.session_state.get("timer_enabled", False)

    st.session_state.board        = deck          # list of 30 image paths
    st.session_state.icon_pool    = icon_pool     # 15 unique icons this game
    st.session_state.matched      = set()
    st.session_state.first_pick   = None
    st.session_state.pending_flip = []
    st.session_state.turn_passed  = False
    st.session_state.moves        = 0
    st.session_state.scores       = [0] * n
    st.session_state.current      = 0
    st.session_state.game_over    = False
    st.session_state.message      = "🃏  Flip two cards to find a match!"
    st.session_state.start_time   = time.time() if timer_on else None


# ── Time-up handler ──────────────────────────────────────────────────────────
def end_game_time_up():
    s = st.session_state
    s.game_over = True
    n = s.num_players
    if n > 1:
        top     = max(s.scores)
        winners = [f"Player {i+1}" for i, sc in enumerate(s.scores) if sc == top]
        s.message = (
            f"⏰  Time's up!  {'  &  '.join(winners)} "
            f"win{'s' if len(winners)==1 else ''} with {top} pair{'s' if top != 1 else ''}! "
            "Click **New Game** to play again."
        )
    else:
        pairs     = len(s.matched) // 2
        s.message = (
            f"⏰  Time's up!  You found {pairs} / 15 pairs. "
            "Click **New Game** to try again!"
        )


# ── Click handler ────────────────────────────────────────────────────────────
def handle_click(idx: int):
    s   = st.session_state
    if s.game_over:
        return
    n   = s.num_players
    cur = s.current

    # ── Clear pending mismatch (turn already advanced at mismatch time) ──────
    if s.pending_flip:
        s.pending_flip = []
        s.first_pick   = None
        s.turn_passed  = False

    if idx in s.matched or idx == s.first_pick:
        return

    if s.first_pick is None:
        # ── First pick ───────────────────────────────────────────────────────
        s.first_pick = idx
        name = f"Player {s.current + 1}" if n > 1 else "You"
        s.message = f"Good pick, {name}!  Now find its match…"

    else:
        # ── Second pick ──────────────────────────────────────────────────────
        s.moves += 1
        first = s.first_pick

        if s.board[first] == s.board[idx]:              # ✅ MATCH
            s.matched.add(first)
            s.matched.add(idx)
            s.first_pick = None
            s.scores[cur] += 1
            pairs = len(s.matched) // 2
            name  = f"Player {cur + 1}" if n > 1 else "You"

            if len(s.matched) == TOTAL:
                s.game_over = True
                if n > 1:
                    top     = max(s.scores)
                    winners = [f"Player {i+1}" for i, sc in enumerate(s.scores) if sc == top]
                    s.message = (
                        f"🎉  Game over!  {'  &  '.join(winners)} "
                        f"win{'s' if len(winners)==1 else ''} with {top} pairs!  "
                        "Click **New Game** to play again."
                    )
                else:
                    s.message = (
                        f"🎉  You matched ALL 15 pairs in {s.moves} moves!  "
                        "Click **New Game** to play again."
                    )
            else:
                extra = "  — take another turn!" if n > 1 else ""
                s.message = f"✅  Match for {name}!  {pairs} / 15 pairs found.{extra}"

        else:                                            # ❌ NO MATCH
            s.pending_flip = [first, idx]
            s.first_pick   = None
            if n > 1:
                s.current  = (cur + 1) % n
                nxt_name   = f"Player {s.current + 1}"
                s.message  = (
                    f"❌  No match!  {nxt_name}, click any card to flip those back."
                )
            else:
                s.message = "❌  No match — click any card to flip those back."
            s.turn_passed = True


# ── Session-state boot ───────────────────────────────────────────────────────
if "num_players"    not in st.session_state: st.session_state.num_players    = 1
if "timer_enabled"  not in st.session_state: st.session_state.timer_enabled  = False
if "timer_duration" not in st.session_state: st.session_state.timer_duration = 300
if "board"          not in st.session_state: init_game()
if "turn_passed"    not in st.session_state: st.session_state.turn_passed    = False
if "game_over"      not in st.session_state: st.session_state.game_over      = False
if "start_time"     not in st.session_state: st.session_state.start_time     = None


# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* ── Face-down card buttons ── */
    div[data-testid="stHorizontalBlock"] div.stButton > button {
        font-size: 3.2rem;
        line-height: 1;
        height: 7.4rem;
        width: 100%;
        min-width: 0;
        padding: 0;
        border-radius: 14px;
        border: 3px solid #ccc;
        background: #f0f4ff;
        transition: background 0.15s, transform 0.12s;
    }
    div[data-testid="stHorizontalBlock"] div.stButton > button:hover:not(:disabled) {
        background: #dce8ff;
        transform: scale(1.06);
        border-color: #7aadff;
    }
    /* Remove extra padding Streamlit adds around markdown/image blocks */
    div[data-testid="stHorizontalBlock"] div[data-testid="stMarkdownContainer"] p {
        margin: 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Auto-refreshing timer fragment ───────────────────────────────────────────
@st.fragment(run_every="1s")
def timer_widget():
    s = st.session_state
    if not s.timer_enabled or s.start_time is None:
        return

    remaining  = max(0.0, s.timer_duration - (time.time() - s.start_time))
    mins, secs = divmod(int(remaining), 60)
    pct        = remaining / s.timer_duration if s.timer_duration > 0 else 0

    if s.game_over:
        bar_color, bg_color, txt_color = "#95a5a6", "#ecf0f1", "#7f8c8d"
    elif remaining > s.timer_duration * 0.4:
        bar_color, bg_color, txt_color = "#2ecc71", "#d5f5e3", "#1a7a45"
    elif remaining > 30:
        bar_color, bg_color, txt_color = "#f39c12", "#fef9e7", "#b7770d"
    else:
        bar_color, bg_color, txt_color = "#e74c3c", "#fdedec", "#c0392b"

    bar_width = max(0, int(pct * 100))

    st.markdown(
        f"""
        <div style="
            background:{bg_color};
            border:3px solid {bar_color};
            border-radius:16px;
            padding:12px 24px;
            margin-bottom:8px;
            text-align:center;
        ">
            <div style="font-size:3.6rem;font-weight:900;color:{txt_color};
                        letter-spacing:4px;line-height:1.1;">
                ⏱&nbsp; {mins:02d}:{secs:02d}
            </div>
            <div style="background:#ddd;border-radius:8px;height:14px;
                        margin-top:8px;overflow:hidden;">
                <div style="background:{bar_color};width:{bar_width}%;height:100%;
                            border-radius:8px;transition:width 0.9s linear;"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if remaining <= 0 and not s.game_over:
        end_game_time_up()
        st.rerun()


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️  Game Setup")

    n_choice = st.radio(
        "Number of players",
        options=[1, 2, 3],
        index=st.session_state.num_players - 1,
        horizontal=True,
    )
    if n_choice != st.session_state.num_players:
        st.session_state.num_players = n_choice
        init_game()
        st.rerun()

    st.divider()

    st.subheader("⏱  Timer")
    timer_on = st.toggle("Enable countdown timer", value=st.session_state.timer_enabled)
    if timer_on != st.session_state.timer_enabled:
        st.session_state.timer_enabled = timer_on
        st.session_state.start_time    = time.time() if timer_on else None
        st.rerun()

    dur_mins = st.slider(
        "Time limit (minutes)",
        min_value=1, max_value=10,
        value=st.session_state.timer_duration // 60,
        step=1,
        disabled=not timer_on,
    )
    if dur_mins * 60 != st.session_state.timer_duration:
        st.session_state.timer_duration = dur_mins * 60

    st.divider()

    st.subheader("🏆  Scoreboard")
    for i in range(st.session_state.num_players):
        color     = PLAYER_COLORS[i]
        score     = st.session_state.scores[i]
        is_active = (
            st.session_state.num_players > 1
            and i == st.session_state.current
            and not st.session_state.game_over
        )
        marker = "  ◀ your turn" if is_active else ""
        st.markdown(
            f"<span style='color:{color};font-size:1.1rem;font-weight:bold;'>"
            f"Player {i+1}:  {score} pair{'s' if score != 1 else ''}{marker}"
            f"</span>",
            unsafe_allow_html=True,
        )

    st.divider()
    st.write(f"**Total moves:** {st.session_state.moves}")


# ── Main header ───────────────────────────────────────────────────────────────
st.title("🃏  Memory Match!")

timer_widget()

header_left, header_right = st.columns([4, 1])
with header_left:
    pairs_found = len(st.session_state.matched) // 2
    cur_color   = PLAYER_COLORS[st.session_state.current]

    if st.session_state.num_players > 1 and not st.session_state.game_over:
        turn_label = (
            f"<span style='color:{cur_color};font-weight:bold;'>"
            f"Player {st.session_state.current + 1}'s turn</span>  ·  "
        )
    else:
        turn_label = ""

    st.markdown(turn_label + st.session_state.message, unsafe_allow_html=True)
    st.write(
        f"**Pairs found:** {pairs_found} / 15  ·  "
        f"**Moves:** {st.session_state.moves}"
    )

with header_right:
    if st.button("🔄  New Game", use_container_width=True):
        init_game()
        st.rerun()

st.divider()


# ── Card grid ─────────────────────────────────────────────────────────────────
face_up: set = set(st.session_state.matched)
if st.session_state.first_pick is not None:
    face_up.add(st.session_state.first_pick)
face_up.update(st.session_state.pending_flip)

for row in range(ROWS):
    cols = st.columns(COLS, gap="small")
    for col in range(COLS):
        idx        = row * COLS + col
        is_matched = idx in st.session_state.matched
        img_path   = st.session_state.board[idx]

        with cols[col]:
            if idx in face_up:
                # ── Face-up: show the character icon ────────────────────────
                st.markdown(
                    card_face_html(img_path, matched=is_matched),
                    unsafe_allow_html=True,
                )
            else:
                # ── Face-down: clickable button ──────────────────────────────
                is_disabled = st.session_state.game_over
                if st.button(
                    "🃏",
                    key=f"card_{idx}",
                    disabled=is_disabled,
                    use_container_width=True,
                ):
                    handle_click(idx)
                    st.rerun()
