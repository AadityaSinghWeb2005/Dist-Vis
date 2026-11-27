"""
Distributed Systems Demo - Streamlit app
Run with:  streamlit run app.py
"""
import numpy as np
import pandas as pd
import streamlit as st

import algorithms as algo
import viz

st.set_page_config(page_title="Distributed Systems Demo", page_icon="🌐", layout="wide")

# --------------------------------------------------------------------------
# Sidebar + header
# --------------------------------------------------------------------------
st.sidebar.title("🌐 Distributed Systems")
st.sidebar.markdown(
    """
**Demos**
1. Logical Clocks
2. Leader Election
3. Consistent Hashing
4. Quorum Replication
5. Two-Phase Commit
6. Load Balancing

All nodes are **simulated** inside one Python process.
"""
)
st.sidebar.caption("Built with Python and Streamlit.")

st.title("Distributed Systems - Interactive Demo")
st.caption("Pick a tab, change the parameters and watch the algorithm behave.")

tabs = st.tabs([
    "1. Logical Clocks", "2. Leader Election", "3. Consistent Hashing",
    "4. Quorum Replication", "5. Two-Phase Commit", "6. Load Balancing",
])

# ==========================================================================
# 1. Logical clocks
# ==========================================================================
with tabs[0]:
    st.header("Lamport & Vector Clocks")
    st.write(
        "There is no global clock in a distributed system. Logical clocks capture the "
        "**happened-before** relation. Add events below and see the timestamps."
    )

    if "events" not in st.session_state:
        st.session_state.events = []

    def load_example():
        st.session_state.clock_n = 3
        st.session_state.events = [
            ("local", 0), ("send", 0, 1), ("send", 1, 2),
            ("local", 2), ("send", 2, 0), ("local", 1),
        ]

    def clear_events():
        st.session_state.events = []

    n = st.slider("Number of processes", 2, 5, 3, key="clock_n")
    st.session_state.events = [e for e in st.session_state.events if all(x < n for x in e[1:])]

    c1, c2, c3, c4 = st.columns([2, 1, 1, 1])
    kind = c1.radio("Event type", ["Local event", "Send message"], horizontal=True, key="clock_kind")
    src = c2.selectbox("Process", list(range(n)), format_func=lambda x: f"P{x}", key="clock_src")
    dst_options = [p for p in range(n) if p != src]
    dst = c3.selectbox("Send to", dst_options, format_func=lambda x: f"P{x}", key="clock_dst")
    c4.write("")
    c4.write("")
    if c4.button("➕ Add event", key="clock_add"):
        if kind == "Local event":
            st.session_state.events.append(("local", src))
        else:
            st.session_state.events.append(("send", src, dst))
        st.rerun()

    b1, b2, _ = st.columns([1, 1, 4])
    b1.button("Load example", on_click=load_example, key="clock_example")
    b2.button("Clear", on_click=clear_events, key="clock_clear")

    log = algo.simulate_clocks(n, st.session_state.events)
    if not log:
        st.info("No events yet. Click **Load example** or add some events.")
    else:
        st.pyplot(viz.timeline_figure(n, log))
        df = pd.DataFrame({
            "#": range(1, len(log) + 1),
            "Event": [e["desc"] for e in log],
            "Lamport": [e["lamport"] for e in log],
            "Vector clock": [str(e["vector"]) for e in log],
        })
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.subheader("Are two events causally related?")
        opts = list(range(len(log)))
        fmt = lambda i: f"#{i + 1}  {log[i]['desc']}  {log[i]['vector']}"
        x1, x2 = st.columns(2)
        a = x1.selectbox("Event A", opts, format_func=fmt, key="clock_a")
        b = x2.selectbox("Event B", opts, index=len(opts) - 1, format_func=fmt, key="clock_b")
        rel = algo.vc_relation(log[a]["vector"], log[b]["vector"])
        if "CONCURRENT" in rel:
            st.warning(rel)
        else:
            st.success(rel)
        st.caption(
            "Lamport clocks: if A -> B then L(A) < L(B), but not the other way round. "
            "Vector clocks can detect concurrency exactly."
        )

# ==========================================================================
# 2. Leader election (Bully)
# ==========================================================================
with tabs[1]:
    st.header("Leader Election - Bully Algorithm")
    st.write(
        "When the coordinator fails, a node starts an election by messaging all nodes with a "
        "**higher id**. The highest alive node always becomes the new leader."
    )

    n_nodes = st.slider("Number of nodes", 3, 8, 5, key="bully_n")
    st.write("**Which nodes are alive?**")
    cols = st.columns(n_nodes)
    alive = {}
    for i in range(n_nodes):
        alive[i + 1] = cols[i].checkbox(f"Node {i + 1}", value=True, key=f"bully_alive_{n_nodes}_{i + 1}")

    alive_ids = [i for i, a in alive.items() if a]
    if not alive_ids:
        st.error("All nodes are down!")
    else:
        initiator = st.selectbox("Node that detects the failure and starts the election",
                                 alive_ids, key=f"bully_init_{n_nodes}")
        left, right = st.columns([1, 1])
        if st.button("▶ Run election", key="bully_run"):
            leader, lines = algo.bully_election(alive, initiator)
            st.session_state.bully_result = (dict(alive), initiator, leader, lines)

        res = st.session_state.get("bully_result")
        if res and set(res[0].keys()) == set(alive.keys()) and res[0] == alive:
            r_alive, r_init, r_leader, r_lines = res
            left.pyplot(viz.election_figure(r_alive, leader=r_leader, initiator=r_init))
            right.success(f"New leader: Node {r_leader}")
            right.code("\n".join(r_lines))
            right.caption(f"Messages exchanged: {len(r_lines)} log lines")
        else:
            left.pyplot(viz.election_figure(alive, initiator=initiator))
            right.info("Choose which nodes are down, then press **Run election**.")

# ==========================================================================
# 3. Consistent hashing
# ==========================================================================
with tabs[2]:
    st.header("Consistent Hashing")
    st.write(
        "With `hash(key) % N`, adding or removing a server remaps almost every key. "
        "A **hash ring** moves only about `1/N` of the keys."
    )

    c1, c2, c3, c4 = st.columns(4)
    n_srv = c1.slider("Servers (before)", 3, 8, 4, key="ch_n")
    vn = c2.slider("Virtual nodes / server", 1, 100, 20, key="ch_v")
    n_keys = c3.slider("Number of keys", 100, 5000, 1000, step=100, key="ch_k")
    change = c4.radio("Change", ["Add a server", "Remove a server"], key="ch_change")

    before_nodes = [f"Node-{i + 1}" for i in range(n_srv)]
    if change == "Add a server":
        after_nodes = before_nodes + [f"Node-{n_srv + 1}"]
    else:
        after_nodes = before_nodes[:-1]
    keys = [f"key-{i}" for i in range(n_keys)]

    ch_before = algo.assign_consistent(keys, before_nodes, vn)
    ch_after = algo.assign_consistent(keys, after_nodes, vn)
    mod_before = algo.assign_modulo(keys, before_nodes)
    mod_after = algo.assign_modulo(keys, after_nodes)

    moved_ch = algo.count_moved(ch_before, ch_after)
    moved_mod = algo.count_moved(mod_before, mod_after)

    m1, m2, m3 = st.columns(3)
    m1.metric("Keys moved - hash % N", f"{moved_mod}  ({moved_mod / n_keys:.0%})")
    m2.metric("Keys moved - consistent hashing", f"{moved_ch}  ({moved_ch / n_keys:.0%})")
    m3.metric("Ideal (1/N)", f"{1 / max(len(before_nodes), len(after_nodes)):.0%}")

    left, right = st.columns([1, 1])
    with left:
        st.subheader("Hash ring (before)")
        sample = {k: ch_before[k] for k in keys[:300]}
        st.pyplot(viz.hash_ring_figure(before_nodes, vn, sample))
        st.caption("Big dots = virtual nodes, small dots = keys (first 300 shown), "
                   "coloured by the server that owns them.")
    with right:
        st.subheader("Keys per server")
        all_nodes = sorted(set(before_nodes) | set(after_nodes))
        dist = pd.DataFrame({
            "Before": pd.Series(list(ch_before.values())).value_counts().reindex(all_nodes, fill_value=0),
            "After": pd.Series(list(ch_after.values())).value_counts().reindex(all_nodes, fill_value=0),
        })
        st.bar_chart(dist)
        st.caption("Try 1 virtual node vs 100 - more virtual nodes give a more even load.")

# ==========================================================================
# 4. Quorum replication
# ==========================================================================
with tabs[3]:
    st.header("Quorum Replication (N, R, W)")
    st.write(
        "Data is stored on **N** replicas. A write must reach **W** replicas, a read asks **R** replicas. "
        "If **R + W > N** every read overlaps the latest write, so it is never stale."
    )

    n_rep = st.slider("Replicas (N)", 3, 7, 5, key="q_n")
    if "q_store" not in st.session_state or st.session_state.q_store.n != n_rep:
        st.session_state.q_store = algo.QuorumStore(n_rep)
        st.session_state.q_log = []
    store = st.session_state.q_store

    c1, c2, c3 = st.columns(3)
    w = c1.slider("Write quorum (W)", 1, n_rep, 2, key=f"q_w_{n_rep}")
    r = c2.slider("Read quorum (R)", 1, n_rep, 2, key=f"q_r_{n_rep}")
    down_list = c3.multiselect("Replicas that are DOWN", list(range(n_rep)),
                               format_func=lambda x: f"Replica {x}", key=f"q_down_{n_rep}")
    down = set(down_list)

    if r + w > n_rep:
        st.success(f"R + W = {r + w} > N = {n_rep}  ->  STRONG consistency (reads always see the latest write)")
    else:
        st.warning(f"R + W = {r + w} <= N = {n_rep}  ->  EVENTUAL consistency (stale reads are possible)")

    a1, a2, a3, a4 = st.columns([2, 1, 1, 1])
    value = a1.text_input("Value to write", value="hello", key="q_value")
    a2.write("")
    a2.write("")
    a3.write("")
    a3.write("")
    a4.write("")
    a4.write("")
    if a2.button("✍️ Write", key="q_write"):
        ok, chosen, msg = store.write(value, w, down)
        st.session_state.q_log.append(msg)
    if a3.button("📖 Read", key="q_read"):
        rep, chosen, msg = store.read(r, down)
        st.session_state.q_log.append(msg)
    if a4.button("🔄 Sync all", key="q_sync"):
        store.sync_all(down)
        st.session_state.q_log.append("ANTI-ENTROPY: all alive replicas synchronised to the latest version")

    rows = []
    for i, rep in enumerate(store.replicas):
        rows.append({
            "Replica": f"Replica {i}",
            "Status": "DOWN" if i in down else "UP",
            "Value": rep["value"],
            "Version": rep["version"],
            "Up to date": "yes" if rep["version"] == store.latest_version else "STALE",
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    p = store.stale_probability(r, down)
    if p is not None:
        st.metric("Probability a read returns stale data (1000 simulated reads)", f"{p:.1%}")

    st.subheader("Operation log")
    if st.session_state.q_log:
        st.code("\n".join(reversed(st.session_state.q_log[-12:])))
    else:
        st.info("Press Write, then Read a few times. Try W=1, R=1 to see stale reads.")

# ==========================================================================
# 5. Two-phase commit
# ==========================================================================
with tabs[4]:
    st.header("Two-Phase Commit (2PC)")
    st.write(
        "A coordinator asks all participants to **PREPARE**. If every one votes YES it sends "
        "**COMMIT**, otherwise **ABORT**. This guarantees atomicity across nodes."
    )

    n_part = st.slider("Participants", 2, 5, 3, key="tpc_n")
    cols = st.columns(n_part)
    votes = {}
    for i in range(n_part):
        votes[f"Participant {i + 1}"] = cols[i].selectbox(
            f"Participant {i + 1}", ["YES", "NO", "CRASH"], key=f"tpc_vote_{n_part}_{i}")
    coord_crash = st.checkbox("Coordinator crashes after collecting votes (before deciding)",
                              key="tpc_crash")

    if st.button("▶ Run transaction", key="tpc_run"):
        st.session_state.tpc_result = algo.two_phase_commit(votes, coord_crash)

    res = st.session_state.get("tpc_result")
    if res:
        lines, states, decision = res
        left, right = st.columns([3, 2])
        left.code("\n".join(lines))
        if decision == "COMMIT":
            right.success(f"Decision: {decision}")
        elif decision == "ABORT":
            right.error(f"Decision: {decision}")
        else:
            right.warning(f"Decision: {decision}")
        right.dataframe(pd.DataFrame({"Participant": list(states.keys()),
                                      "Final state": list(states.values())}),
                        use_container_width=True, hide_index=True)
        if coord_crash:
            st.warning("This is the famous **blocking problem** of 2PC: READY participants must wait "
                       "for the coordinator to recover. 3PC and Paxos/Raft-based commit avoid this.")
    else:
        st.info("Choose the votes and press **Run transaction**. "
                "Try one NO vote, one CRASH, or a coordinator crash.")

# ==========================================================================
# 6. Load balancing
# ==========================================================================
with tabs[5]:
    st.header("Load Balancing Algorithms")
    st.write("Simulate incoming requests and see how each algorithm spreads them over the servers.")

    c1, c2, c3 = st.columns(3)
    n_s = c1.slider("Servers", 2, 6, 4, key="lb_n")
    n_req = c2.slider("Requests", 100, 5000, 1000, step=100, key="lb_req")
    seed = c3.number_input("Random seed", 0, 9999, 7, key="lb_seed")

    st.write("**Server weights** (used by Weighted Round Robin)")
    wcols = st.columns(n_s)
    weights = [wcols[i].number_input(f"Server {i + 1}", 1, 10, 1, key=f"lb_w_{n_s}_{i}") for i in range(n_s)]
    slow = st.checkbox("Server 1 is slow (its requests take 3x longer)", key="lb_slow")

    chosen = st.selectbox("Algorithm to inspect", algo.LB_ALGOS, key="lb_algo")
    counts, peak = algo.simulate_lb(chosen, n_s, weights, n_req, int(seed), slow)
    names = [f"Server {i + 1}" for i in range(n_s)]

    left, right = st.columns(2)
    left.subheader("Requests handled")
    left.bar_chart(pd.DataFrame({"Requests": counts}, index=names))
    right.subheader("Peak concurrent connections")
    right.bar_chart(pd.DataFrame({"Peak connections": peak}, index=names))

    st.subheader("Algorithm comparison")
    rows = []
    for a in algo.LB_ALGOS:
        c, p = algo.simulate_lb(a, n_s, weights, n_req, int(seed), slow)
        rows.append({
            "Algorithm": a,
            "Std-dev of request counts": round(float(np.std(c)), 1),
            "Max peak connections": max(p),
            "Requests per server": str(c),
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    st.caption("Tick 'Server 1 is slow' - Least Connections adapts automatically, Round Robin does not. "
               "Weighted RR intentionally gives uneven counts when weights differ.")

st.divider()
st.caption("Distributed Systems Mini Project - Demo")
