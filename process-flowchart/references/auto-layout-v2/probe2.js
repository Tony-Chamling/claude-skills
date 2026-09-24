// Probe 2: ITC Reco shape - decision with West/East exits that rejoin, then a 3-way split that rejoins at End.
const ELK = require('elkjs');
const elk = new ELK();
const P = { N: 'NORTH', S: 'SOUTH', E: 'EAST', W: 'WEST' };
const box = (id, w, h, sides) => ({
  id, width: w, height: h,
  layoutOptions: { 'org.eclipse.elk.portConstraints': 'FIXED_SIDE' },
  ports: sides.map((s) => ({ id: id + '_' + s, layoutOptions: { 'org.eclipse.elk.port.side': P[s] } })),
});
const E = (id, a, sa, b, sb) => ({ id, sources: [a + '_' + sa], targets: [b + '_' + sb] });

const graph = {
  id: 'root',
  layoutOptions: {
    'org.eclipse.elk.algorithm': 'layered', 'org.eclipse.elk.direction': 'DOWN',
    'org.eclipse.elk.edgeRouting': 'ORTHOGONAL', 'org.eclipse.elk.spacing.nodeNode': '30',
    'org.eclipse.elk.layered.spacing.nodeNodeBetweenLayers': '20',
    'org.eclipse.elk.layered.nodePlacement.strategy': 'BRANDES_KOEPF',
  },
  children: [
    box('start', 110, 28, ['S']), box('p1', 250, 34, ['N', 'S']), box('p2', 250, 46, ['N', 'S']),
    box('d1', 170, 80, ['N', 'W', 'E']), box('p3', 150, 34, ['N', 'S']), box('p4', 150, 40, ['N', 'S']),
    box('p5', 250, 52, ['N', 'W', 'E', 'S']), box('p6', 250, 34, ['N', 'S']), box('p7', 250, 46, ['N', 'S']),
    box('p8', 250, 48, ['N', 'S']), box('d2', 170, 76, ['N', 'W', 'S', 'E']),
    box('c1', 180, 40, ['N', 'S']), box('c2', 180, 40, ['N', 'S']), box('c3', 180, 40, ['N', 'S']),
    box('a1', 180, 50, ['N', 'S']), box('a2', 180, 60, ['N', 'S']), box('a3', 180, 50, ['N', 'S']),
    box('end', 110, 28, ['N', 'W', 'E']),
  ],
  edges: [
    E('e1', 'start', 'S', 'p1', 'N'), E('e2', 'p1', 'S', 'p2', 'N'), E('e3', 'p2', 'S', 'd1', 'N'),
    E('yes', 'd1', 'W', 'p3', 'N'), E('no', 'd1', 'E', 'p4', 'N'),
    E('m1', 'p3', 'S', 'p5', 'W'), E('m2', 'p4', 'S', 'p5', 'E'),
    E('e5', 'p5', 'S', 'p6', 'N'), E('e6', 'p6', 'S', 'p7', 'N'), E('e7', 'p7', 'S', 'p8', 'N'),
    E('e8', 'p8', 'S', 'd2', 'N'),
    E('k1', 'd2', 'W', 'c1', 'N'), E('k2', 'd2', 'S', 'c2', 'N'), E('k3', 'd2', 'E', 'c3', 'N'),
    E('f1', 'c1', 'S', 'a1', 'N'), E('f2', 'c2', 'S', 'a2', 'N'), E('f3', 'c3', 'S', 'a3', 'N'),
    E('z1', 'a1', 'S', 'end', 'W'), E('z2', 'a2', 'S', 'end', 'N'), E('z3', 'a3', 'S', 'end', 'E'),
  ],
};

const hit = (p, q, n) => {
  const x1 = Math.min(p.x, q.x), x2 = Math.max(p.x, q.x), y1 = Math.min(p.y, q.y), y2 = Math.max(p.y, q.y);
  return x2 > n.x + 1 && x1 < n.x + n.width - 1 && y2 > n.y + 1 && y1 < n.y + n.height - 1;
};
const overlap = (a, b) => a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;

elk.layout(graph).then((g) => {
  for (const n of g.children) console.log('node', n.id.padEnd(5), 'x', String(Math.round(n.x)).padStart(4), 'y', String(Math.round(n.y)).padStart(4));
  let cross = 0, over = 0, bends = 0;
  for (const e of g.edges) {
    const s = e.sections[0], pts = [s.startPoint, ...(s.bendPoints || []), s.endPoint];
    bends += pts.length - 2;
    const own = [e.sources[0].split('_')[0], e.targets[0].split('_')[0]];
    for (let i = 0; i < pts.length - 1; i++) for (const n of g.children)
      if (!own.includes(n.id) && hit(pts[i], pts[i + 1], n)) { cross++; console.log('CROSSES', e.id, 'through', n.id); }
  }
  const ns = g.children;
  for (let i = 0; i < ns.length; i++) for (let j = i + 1; j < ns.length; j++) if (overlap(ns[i], ns[j])) { over++; console.log('OVERLAP', ns[i].id, ns[j].id); }
  console.log('canvas', Math.round(g.width), 'x', Math.round(g.height), '| crossings:', cross, '| node overlaps:', over, '| total bends:', bends);
}).catch((err) => { console.error('LAYOUT FAILED', err); process.exit(1); });
