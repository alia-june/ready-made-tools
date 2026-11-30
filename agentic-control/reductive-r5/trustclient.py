"""Stateless evaluation adapter. The supplied root interface must be authentic.
No network, retry loop, signing key, persistence or local effect route.
"""
import pure as p

def propose_from_view(view,raw):
    v=p.exact(p.parse(view),('root','config','state','observed'))
    return p.propose(p.encode(v['config']),p.encode(p.parse(raw)),p.encode(v['state']),v['observed'])

def submit(root,namespace,raw):
    existing=root.lookup(namespace,raw)
    if existing is not None: return existing
    view=root.view(namespace)
    proposal=propose_from_view(view,raw)
    return root.accept(namespace,raw,proposal)
