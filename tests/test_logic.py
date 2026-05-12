from __future__ import annotations

import networkx as nx
from hypothesis import given, settings
from hypothesis import strategies as st

from syllog.logic import find_attack_paths, insert_events
from tests.conftest import make_ssh_event


def test_empty_db_no_paths(db):
    assert find_attack_paths(db) == []


def test_single_hop_not_returned(db):
    insert_events(db, [make_ssh_event("A", "B")])
    assert find_attack_paths(db) == []


def test_two_hops_returned(db):
    insert_events(db, [make_ssh_event("A", "B"), make_ssh_event("B", "C")])
    paths = find_attack_paths(db)
    assert len(paths) == 1
    p = paths[0]
    assert p.source == "A"
    assert p.destination == "C"
    assert p.hops == 2
    assert p.path == ("A", "B", "C")


def test_failure_events_ignored(db):
    insert_events(
        db,
        [
            make_ssh_event("A", "B", success=True),
            make_ssh_event("B", "C", success=False),
            make_ssh_event("C", "D", success=True),
        ],
    )
    # B->C failed; A->B->? has no successful continuation.
    assert find_attack_paths(db) == []


def test_self_loop_ignored(db):
    # A -> A -> B should not produce a "path" through the self-loop.
    insert_events(
        db,
        [
            make_ssh_event("A", "A"),
            make_ssh_event("A", "B"),
        ],
    )
    # Only A->A is a single-hop, and A->A->B is a one-real-hop chain (cycle
    # prevention drops the loop). Result: nothing multi-hop.
    assert find_attack_paths(db) == []


def test_start_and_end_filter(db):
    insert_events(
        db,
        [
            make_ssh_event("A", "B"),
            make_ssh_event("B", "C"),
            make_ssh_event("C", "D"),
            make_ssh_event("X", "Y"),
            make_ssh_event("Y", "Z"),
        ],
    )
    paths = find_attack_paths(db, start="A")
    assert all(p.source == "A" for p in paths)
    assert {p.destination for p in paths} == {"C", "D"}

    end_d = find_attack_paths(db, start="A", end="D")
    assert len(end_d) == 1
    assert end_d[0].path == ("A", "B", "C", "D")


def test_strict_user_blocks_cross_user_chains(db):
    insert_events(
        db,
        [
            make_ssh_event("A", "B", user="alice"),
            make_ssh_event("B", "C", user="alice"),
            make_ssh_event("B", "X", user="bob"),
            make_ssh_event("X", "Y", user="bob"),
        ],
    )
    lenient = find_attack_paths(db, strict_user=False)
    strict = find_attack_paths(db, strict_user=True)

    # Lenient: A->B->C, A->B->X, A->B->X->Y, B->X->Y => 4 paths
    assert {p.path for p in lenient} == {
        ("A", "B", "C"),
        ("A", "B", "X"),
        ("A", "B", "X", "Y"),
        ("B", "X", "Y"),
    }
    # Strict-user: only same-user chains. A->B->C (alice), B->X->Y (bob).
    assert {(p.path, p.user) for p in strict} == {
        (("A", "B", "C"), "alice"),
        (("B", "X", "Y"), "bob"),
    }


def test_strict_user_full_chain(db):
    """The synthetic-data chain: same user across all hops survives strict mode."""
    insert_events(
        db,
        [
            make_ssh_event("203.0.113.7", "10.0.0.5", user="svc-deploy"),
            make_ssh_event("10.0.0.5", "10.0.1.20", user="svc-deploy"),
            make_ssh_event("10.0.1.20", "10.0.2.40", user="svc-deploy"),
            make_ssh_event("10.0.2.40", "10.0.3.99", user="svc-deploy"),
        ],
    )
    paths = find_attack_paths(db, strict_user=True)
    longest = max(paths, key=lambda p: p.hops)
    assert longest.hops == 4
    assert longest.path == (
        "203.0.113.7",
        "10.0.0.5",
        "10.0.1.20",
        "10.0.2.40",
        "10.0.3.99",
    )
    assert longest.user == "svc-deploy"


# Hypothesis property test: Cozo's transitive closure (multi-hop paths)
# agrees with networkx's `descendants` filtered by shortest-path-length >= 2.
# We only check the *set of (src, dst) pairs* — Cozo enumerates every simple
# path while networkx counts reachability, so paths-with-the-same-endpoints
# would be a noisy comparison.


@st.composite
def directed_graph_strategy(draw):
    n = draw(st.integers(min_value=2, max_value=6))
    nodes = [f"H{i}" for i in range(n)]
    edges = draw(
        st.lists(
            st.tuples(st.sampled_from(nodes), st.sampled_from(nodes)).filter(
                lambda e: e[0] != e[1]
            ),
            min_size=1,
            max_size=15,
            unique=True,
        )
    )
    return nodes, edges


@given(directed_graph_strategy())
@settings(max_examples=60, deadline=None)
def test_reachable_pairs_match_networkx(graph):
    from syllog.logic import ensure_schema, open_db

    nodes, edges = graph
    with open_db() as client:
        ensure_schema(client)
        insert_events(client, [make_ssh_event(s, d) for s, d in edges])
        cozo_pairs = {(p.source, p.destination) for p in find_attack_paths(client)}

    g = nx.DiGraph()
    g.add_nodes_from(nodes)
    g.add_edges_from(edges)
    # Oracle: an (src, dst) pair is multi-hop reachable iff there exists a
    # simple path with >= 3 nodes (>= 2 edges) from src to dst. The Datalog
    # rule enumerates simple paths and filters to hops >= 2, so this is the
    # honest equivalent.
    nx_pairs: set[tuple[str, str]] = set()
    for src in nodes:
        for dst in nodes:
            if src == dst:
                continue
            for p in nx.all_simple_paths(g, src, dst, cutoff=len(nodes)):
                if len(p) >= 3:
                    nx_pairs.add((src, dst))
                    break

    assert cozo_pairs == nx_pairs
