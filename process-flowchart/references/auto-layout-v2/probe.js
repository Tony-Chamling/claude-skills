// Probe: can elkjs lay out a flowchart with a decision (Yes=SOUTH, No=EAST) and a loop-back,
// and does any routed edge segment pass through a node it does not belong to?
const ELK = require('elkjs');
const elk = new ELK();

const box = (id, w, h, ports) => ({
  id, width: w, height: h,
  layoutOptions: { 'org.eclipse.elk.portConstraints': 'FIXED_SIDE' },
  ports: (ports || []).map(([pid, side]) => ({ id: pid, layoutOptions: { 'org.eclipse.elk.port.side': side } })),
});

// Grocery Refill: start -> p1 -> p2 -> p3 -> d1 -(Yes)-> a1 -> end ; d1 -(No)-> back to p2
const graph = {
  id: 'root',
  layoutOptions: {
    'org.eclipse.elk.algorithm': 'layered',
    'org.eclipse.elk.direction': 'DOWN',
    'org.eclipse.elk.edgeRouting': 'ORTHOGONAL',
    'org.eclipse.elk.spacing.nodeNode': '20',
    'org.eclipse.elk.layered.spacing.nodeNodeBetweenLayers': '20',
    'org.eclipse.elk.layered.nodePlacement.strategy': 'BRANDES_KOEPF',
  },
  children: [
    box('start', 110, 28, [['start_s', 'SOUTH']]),
    box('p1', 260, 34, [['p1_n', 'NORTH'], ['p1_s', 'SOUTH']]),
    box('p2', 260, 46, [['p2_n', 'NORTH'], ['p2_s', 'SOUTH'], ['p2_e', 'EAST']]),
    box('p3', 260, 34, [['p3_n', 'NORTH'], ['p3_s', 'SOUTH']]),
    box('d1', 150, 70, [['d1_n', 'NORTH'], ['d1_s', 'SOUTH'], ['d1_e', 'EAST']]),
    box('a1', 260, 46, [['a1_n', 'NORTH'], ['a1_s', 'SOUTH']]),
    box('end', 110, 28, [['end_n', 'NORTH']]),
  ],
  edges: [
    { id: 'e1', sources: ['start_s'], targets: ['p1_n'] },
    { id: 'e2', sources: ['p1_s'], targets: ['p2_n'] },
    { id: 'e3', sources: ['p2_s'], targets: ['p3_n'] },
    { id: 'e4', sources: ['p3_s'], targets: ['d1_n'] },
    { id: 'yes', sources: ['d1_s'], targets: ['a1_n'] },
    { id: 'no_loop', sources: ['d1_e'], targets: ['p2_e'] },
    { id: 'e6', sources: ['a1_s'], targets: ['end_n'] },
  ],
};

function segHitsBox(p, q, n) {
  // Axis-aligned segment vs node rectangle, shrunk 1pt so touching an edge is not a hit.
  const x1 = Math.min(p.x, q.x), x2 = Math.max(p.x, q.x), y1 = Math.min(p.y, q.y), y2 = Math.max(p.y, q.y);
  return x2 > n.x + 1 && x1 < n.x + n.width - 1 && y2 > n.y + 1 && y1 < n.y + n.height - 1;
}

elk.layout(graph).then((g) => {
  for (const n of g.children) console.log('node', n.id, 'x', n.x.toFixed(0), 'y', n.y.toFixed(0), 'w', n.width, 'h', n.height);
  let crossings = 0;
  for (const e of g.edges) {
    const s = e.sections[0];
    const pts = [s.startPoint, ...(s.bendPoints || []), s.endPoint];
    const own = [e.sources[0].split('_')[0], e.targets[0].split('_')[0]];
    for (let i = 0; i < pts.length - 1; i++)
      for (const n of g.children)
        if (!own.includes(n.id) && segHitsBox(pts[i], pts[i + 1], n)) { crossings++; console.log('CROSSES', e.id, 'through', n.id); }
    console.log('edge', e.id, pts.map((p) => `(${p.x.toFixed(0)},${p.y.toFixed(0)})`).join(' -> '));
  }
  console.log('crossings:', crossings);
}).catch((err) => { console.error('LAYOUT FAILED', err); process.exit(1); });
