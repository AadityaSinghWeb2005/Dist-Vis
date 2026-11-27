# Distributed Systems Demo (Python + Streamlit)

Interactive simulations of classic distributed-systems algorithms.
Everything runs locally in one process (nodes are simulated), so no network setup is needed.

## Run
```
pip install -r requirements.txt
streamlit run app.py
```
(or double-click `run.bat` on Windows / `bash run.sh` on Linux/Mac)

## Demos (one tab each)
1. **Logical Clocks** - Lamport & vector clocks, happened-before / concurrent events
2. **Leader Election** - Bully algorithm with node failures
3. **Consistent Hashing** - hash ring, virtual nodes, keys moved vs. normal `hash % N`
4. **Quorum Replication** - N / R / W quorums, stale reads, availability
5. **Two-Phase Commit** - commit/abort, participant failures, blocking on coordinator crash
6. **Load Balancing** - round robin, weighted RR, random, least connections, IP hash

## Files
- `app.py`  - Streamlit user interface
- `algorithms.py` - the distributed algorithms (pure Python)
- `viz.py` - matplotlib diagrams
