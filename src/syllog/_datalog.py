"""CozoScript snippets — kept in one place so they're easy to grep and lint.

The whole symbolic core of Syllog lives in these strings. They're plain text
because Cozo has no native Python query builder and a string is the most
honest representation of "this is a Datalog program."
"""

from __future__ import annotations


SCHEMA_DDL: tuple[str, ...] = (
    # Key: (ts, src, dst, user). Multiple events between the same pair survive
    # because the timestamp is part of the key.
    """
    :create connection {
        ts: Int,
        src: String,
        dst: String,
        user: String =>
        outcome: String,
        kind: String,
    }
    """,
)


# Lenient lateral-movement: any successful SSH edge counts as a hop.
# Cycle prevention via `not is_in(dst, prev_path)` lets the rule terminate on
# arbitrary graphs. The final head filters to multi-hop (>= 2) paths because
# direct A->B logins are the boring case.
ATTACK_PATH_LENIENT: str = """
reachable[src, dst, path] :=
    *connection{src, dst, outcome: 'success', kind: 'ssh_login'},
    src != dst,
    path = [src, dst]

reachable[src, dst, path] :=
    reachable[src, mid, prev_path],
    *connection{src: mid, dst, outcome: 'success', kind: 'ssh_login'},
    mid != dst,
    not is_in(dst, prev_path),
    path = append(prev_path, dst)

?[src, dst, hops, path] :=
    reachable[src, dst, path],
    hops = length(path) - 1,
    hops >= 2

:order -hops
"""


# Strict-user variant: the username must match across every hop.
# This is the stricter APT-pattern: lateral movement carried out by the same
# compromised identity. Swap rule, no retraining — the symbolic-reasoning win.
ATTACK_PATH_STRICT_USER: str = """
reachable[src, dst, user, path] :=
    *connection{src, dst, user, outcome: 'success', kind: 'ssh_login'},
    src != dst,
    path = [src, dst]

reachable[src, dst, user, path] :=
    reachable[src, mid, user, prev_path],
    *connection{src: mid, dst, user, outcome: 'success', kind: 'ssh_login'},
    mid != dst,
    not is_in(dst, prev_path),
    path = append(prev_path, dst)

?[src, dst, user, hops, path] :=
    reachable[src, dst, user, path],
    hops = length(path) - 1,
    hops >= 2

:order -hops
"""
