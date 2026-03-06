import random
import streamlit as st

st.set_page_config(page_title="Memory Match! v2", page_icon="🃏", layout="wide")

# ── Emoji pool: 15 unique emoji → 30 cards (15 pairs) ───────────────────────
EMOJI_POOL = [
    "🐯", "🐰", "🦊", "🦦", "🐻",
    "🐼", "🐨", "🦁", "🐸", "🐧",
    "🦄", "🐙", "🦋", "🐝", "🦀",
]

ROWS, COLS = 5, 6
TOTAL      = ROWS * COLS   # 30 cards
FACE_DOWN  = "🃏"
PLAYER_COLORS = ["#FF6B6B", "#4ECDC4", "#FFE66D"]  # red, teal, yellow


# ── Game initialisation ──────────────────────────────────────────────────────
def init_game():
    deck = EMOJI_POOL * 2
    random.shuffle(deck)
    n = st.session_state.get("num_players", 1)
    st.session_state.board        = deck
    st.session_state.matched      = set()
    st.session_state.first_pick   = None
    st.session_state.pending_flip = []
    st.session_state.moves        = 0
    st.session_state.scores       = [0] * n        # one score per player
    st.session_state.current      = 0              # whose turn it is
    st.session_state.message      = "🃏  Flip two cards to find a match!"


# ── Click handler ────────────────────────────────────────────────────────────
def handle_click(idx: int):
    s   = st.session_state
    n   = s.num_players
    cur = s.current

    # If two mismatched cards are showing, hide them and pass the turn
    if s.pending_flip:
        s.pending_flip = []
        s.first_pick   = None
        if n > 1:
            s.current = (cur + 1) % n
            cur = s.current

    # Ignore matched or already-selected card
    if idx in s.matched or idx == s.first_pick:
        return

    if s.first_pick is None:
        s.first_pick = idx
        name = f"Player {cur + 1}" if n > 1 else "You"
        s.message = f"Good pick, {name}! Now find its match…"
    else:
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
                if n > 1:
                    top   = max(s.scores)
                    winners = [
                        f"Player {i+1}"
                        for i, sc in enumerate(s.scores) if sc == top
                    ]
                    winner_str = " & ".join(winners)
                    s.message = (
                        f"🎉  Game over! {winner_str} win(s) with {top} pairs! "
                        "Click **New Game** to play again."
                    )
                else:
                    s.message = (
                        f"🎉  You matched ALL 15 pairs in {s.moves} moves! "
                        "Click **New Game** to play again."
                    )
            else:
                extra = " — take another turn!" if n > 1 else ""
                s.message = f"✅  Match for {name}! {pairs} / 15 pairs found.{extra}"
            # Matched player keeps their turn — DON'T advance current

        else:                                            # ❌ NO MATCH
            s.pending_flip = [first, idx]
            s.first_pick   = None
            nxt = f"Player {((cur + 1) % n) + 1}" if n > 1 else ""
            s.message = (
                f"❌  No match — click any card to flip those back"
                + (f" and pass to {nxt}." if n > 1 else ".")
            )


# ── Session-state setup ──────────────────────────────────────────────────────
if "num_players" not in st.session_state:
    st.session_state.num_players = 1

if "board" not in st.session_state:
    init_game()


# ── CSS: large square cards with big emoji ───────────────────────────────────
st.markdown(
    """
    <style>
    /* Each card button: fixed square, giant emoji */
    div[data-testid="stHorizontalBlock"] div.stButton > button {
        font-size: 2.8rem;
        line-height: 1;
        height: 5.5rem;
        width: 100%;
        min-width: 0;
        padding: 0;
        border-radius: 12px;
        border: 3px solid #ccc;
        background: #f0f4ff;
        transition: background 0.15s, transform 0.1s;
    }
    div[data-testid="stHorizontalBlock"] div.stButton > button:hover:not(:disabled) {
        background: #dce8ff;
        transform: scale(1.07);
        border-color: #7aadff;
    }
    div[data-testid="stHorizontalBlock"] div.stButton > button:disabled {
        opacity: 0.45;
        cursor: default;
        background: #e8ffe8;
        border-color: #a3d9a5;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Sidebar: player setup ────────────────────────────────────────────────────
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
    st.subheader("🏆  Scoreboard")
    for i in range(st.session_state.num_players):
        color  = PLAYER_COLORS[i]
        score  = st.session_state.scores[i]
        marker = " ◀ your turn" if (
            st.session_state.num_players > 1
            and i == st.session_state.current
        ) else ""
        st.markdown(
            f"<span style='color:{color}; font-size:1.1rem; font-weight:bold;'>"
            f"Player {i+1}: {score} pair{'s' if score != 1 else ''}{marker}"
            f"</span>",
            unsafe_allow_html=True,
        )

    st.divider()
    st.write(f"**Total moves:** {st.session_state.moves}")


# ── Header ───────────────────────────────────────────────────────────────────
st.title("🃏  Memory Match!")

header_left, header_right = st.columns([4, 1])
with header_left:
    pairs_found = len(st.session_state.matched) // 2

    # Colour the status bar by current player
    cur_color = PLAYER_COLORS[st.session_state.current]
    if st.session_state.num_players > 1:
        turn_label = (
            f"<span style='color:{cur_color}; font-weight:bold;'>"
            f"Player {st.session_state.current + 1}'s turn</span>  ·  "
        )
    else:
        turn_label = ""

    st.markdown(
        turn_label + st.session_state.message,
        unsafe_allow_html=True,
    )
    st.write(f"**Pairs found:** {pairs_found} / 15  ·  **Moves:** {st.session_state.moves}")

with header_right:
    if st.button("🔄  New Game", use_container_width=True):
        init_game()
        st.rerun()

st.divider()


# ── Which cards are face-up right now? ───────────────────────────────────────
face_up: set = set(st.session_state.matched)
if st.session_state.first_pick is not None:
    face_up.add(st.session_state.first_pick)
face_up.update(st.session_state.pending_flip)


# ── Render the 5 × 6 grid ────────────────────────────────────────────────────
for row in range(ROWS):
    cols = st.columns(COLS, gap="small")
    for col in range(COLS):
        idx = row * COLS + col
        with cols[col]:
            is_matched = idx in st.session_state.matched
            label      = st.session_state.board[idx] if idx in face_up else FACE_DOWN

            if st.button(
                label,
                key=f"card_{idx}",
                disabled=is_matched,
                use_container_width=True,
            ):
                handle_click(idx)
                st.rerun()
