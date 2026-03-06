import random
import streamlit as st

st.set_page_config(page_title="Memory Match!", page_icon="🃏", layout="wide")

# ── Emoji pool: 15 unique emoji → 30 cards (15 pairs) ───────────────────────
EMOJI_POOL = [
    "🐯", "🐰", "🦊", "🦦", "🐻",
    "🐼", "🐨", "🦁", "🐸", "🐧",
    "🦄", "🐙", "🦋", "🐝", "🦀",
]

ROWS, COLS = 5, 6
TOTAL = ROWS * COLS      # 30 cards
FACE_DOWN = "🃏"


# ── Game initialisation ──────────────────────────────────────────────────────
def init_game():
    deck = EMOJI_POOL * 2    # 50 × 2 = 100 cards
    random.shuffle(deck)
    st.session_state.board        = deck
    st.session_state.matched      = set()   # indices permanently revealed
    st.session_state.first_pick   = None    # index of first flipped card
    st.session_state.pending_flip = []      # [i, j] mismatch waiting to hide
    st.session_state.moves        = 0
    st.session_state.message      = "🃏  Flip two cards to find a match!"


# ── Click handler ────────────────────────────────────────────────────────────
def handle_click(idx: int):
    s = st.session_state

    # If two mismatched cards are showing, hide them first
    if s.pending_flip:
        s.pending_flip = []
        s.first_pick   = None

    # Ignore matched cards and re-clicking the same card
    if idx in s.matched or idx == s.first_pick:
        return

    if s.first_pick is None:
        # ── First pick ───────────────────────────────────────────────────────
        s.first_pick = idx
        s.message = "Good pick! Now find its match…"
    else:
        # ── Second pick ──────────────────────────────────────────────────────
        s.moves += 1
        first = s.first_pick

        if s.board[first] == s.board[idx]:          # ✅ MATCH
            s.matched.add(first)
            s.matched.add(idx)
            s.first_pick = None
            pairs = len(s.matched) // 2
            if len(s.matched) == TOTAL:
                s.message = (
                    f"🎉  You matched ALL 15 pairs in {s.moves} moves! "
                    "Click **New Game** to play again."
                )
            else:
                s.message = f"✅  Match! {pairs} / 15 pairs found."
        else:                                        # ❌ NO MATCH
            s.pending_flip = [first, idx]
            s.first_pick   = None
            s.message      = "❌  No match — click any card to flip those back."


# ── Initialise on first load ─────────────────────────────────────────────────
if "board" not in st.session_state:
    init_game()


# ── CSS: make card buttons big and square ────────────────────────────────────
st.markdown(
    """
    <style>
    div[data-testid="stHorizontalBlock"] div.stButton > button {
        font-size: 1.6rem;
        height: 3.2rem;
        width: 100%;
        padding: 0;
        border-radius: 8px;
    }
    div[data-testid="stHorizontalBlock"] div.stButton > button:disabled {
        opacity: 0.50;
        cursor: default;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Header ───────────────────────────────────────────────────────────────────
st.title("🃏  Memory Match!")

header_left, header_right = st.columns([4, 1])
with header_left:
    pairs_found = len(st.session_state.matched) // 2
    st.markdown(st.session_state.message)
    st.write(
        f"**Pairs found:** {pairs_found} / 15  ·  "
        f"**Moves:** {st.session_state.moves}"
    )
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


# ── Render the 10 × 10 grid ──────────────────────────────────────────────────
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
