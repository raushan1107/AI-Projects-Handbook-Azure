"""
app.py - ShopNest Order Helper chat.

Run:  streamlit run app.py
The sidebar "sign-in" is SIMULATED: in a real shop the customer id would come from the login system.
"""

import streamlit as st

import agent
import store

st.set_page_config(page_title="ShopNest Order Helper", page_icon="🛍️")

ICONS = {"tool": "🔧", "search": "📄", "approval": "✋"}


@st.cache_resource
def get_client():
    """Sign in once per app process, not on every rerun."""
    settings = agent.get_settings()
    _, client = agent.connect(settings)
    return client, settings["agent_name"]


def show_steps(steps: list[dict]) -> None:
    if not steps:
        return
    with st.expander(f"What the agent did ({len(steps)})"):
        for s in steps:
            st.markdown(f"{ICONS[s['kind']]} **{s['name']}** `{s['detail'] or '-'}`")
            if s["result"]:
                st.code(s["result"], language="json", wrap_lines=True)


def add_turn(turn: agent.Turn) -> None:
    steps = [vars(s) for s in turn.steps]
    if turn.text or steps:
        st.session_state.messages.append({"role": "assistant", "content": turn.text, "steps": steps})


def run_safely(action) -> None:
    """Run ask/resolve; show a friendly error instead of a traceback."""
    try:
        with st.spinner("Checking..."):
            add_turn(action())
    except Exception as exc:
        st.session_state.error = agent.friendly_error(exc)


# --- Sidebar: who is signed in -----------------------------------------------------------
try:
    customers = store.list_customers()
except FileNotFoundError as exc:
    st.error(str(exc))
    st.stop()

with st.sidebar:
    st.header("🛍️ ShopNest")
    names = {c["customer_id"]: f"{c['name']} ({c['customer_id']})" for c in customers}
    customer_id = st.selectbox("Signed in as (simulated)", list(names), format_func=names.get)
    new_chat = st.button("New conversation", width="stretch")

if new_chat or st.session_state.get("customer_id") != customer_id:
    # A different customer must never see the previous customer's conversation
    st.session_state.customer_id = customer_id
    st.session_state.messages = []
    st.session_state.helper = None
    st.session_state.error = None

if st.session_state.helper is None:
    try:
        client, agent_name = get_client()
    except Exception as exc:
        st.error(agent.friendly_error(exc))
        st.stop()
    st.session_state.helper = agent.OrderHelper(client, agent_name, customer_id)

helper: agent.OrderHelper = st.session_state.helper

with st.sidebar:
    st.metric("Tokens this conversation", f"{helper.tokens:,}")
    st.caption("Try: *Where is my latest order?* · *Can I return the copper bottle?* · "
               "*How long do refunds take?* · *Show me order SN-50040*")

# --- Chat ---------------------------------------------------------------------------------
st.title("Order Helper")
st.caption("Order status, returns and delivery questions. Ask in your own words.")

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        if m["content"]:
            st.markdown(m["content"])
        show_steps(m.get("steps", []))

if st.session_state.error:
    st.error(st.session_state.error)
    st.session_state.error = None

# --- Approval card: the human in the loop --------------------------------------------------
if helper.pending:
    args = helper.pending.args
    # The card shows facts from OUR database, not the model's description of them
    check = store.return_eligibility(customer_id, args.get("order_id", ""), args.get("sku", ""))
    with st.container(border=True):
        st.subheader("✋ Please confirm this return")
        if check["eligible"]:
            st.markdown(f"**{check['item']}** from order **{args['order_id'].upper()}**  \n"
                        f"Refund: **₹{check['refund_inr']:,}**  \nReason: {args.get('reason', '')}")
        else:
            st.warning(f"The shop's records say this can't be returned: {check['reason']}")
        yes, no = st.columns(2)
        if yes.button("Confirm return", type="primary", width="stretch", disabled=not check["eligible"]):
            run_safely(lambda: helper.resolve(True))
            st.rerun()
        if no.button("Cancel", width="stretch"):
            run_safely(lambda: helper.resolve(False))
            st.rerun()

prompt = st.chat_input("Ask about your orders...", disabled=helper.pending is not None)
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    run_safely(lambda: helper.ask(prompt))
    st.rerun()
