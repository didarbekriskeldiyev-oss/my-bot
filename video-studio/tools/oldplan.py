"""Read the literal CLIPS / ALIAS / SKIP of an old projects/pNN/plan.py without running it."""
import ast, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
def old(P):
    out = {}
    for n in ast.parse(open(ROOT / f'projects/{P}/plan.py').read()).body:
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ('CLIPS', 'ALIAS', 'SKIP'):
            try: out[n.targets[0].id] = ast.literal_eval(n.value)
            except Exception: pass
    return out
if __name__ == '__main__':
    import sys
    for P in sys.argv[1:]:
        o = old(P)
        for c in o.get('CLIPS', []): print(P, c[0], c[1], c[4], '|', c[3])
        print(P, 'SKIP', o.get('SKIP')); print(P, 'ALIAS', o.get('ALIAS'))
