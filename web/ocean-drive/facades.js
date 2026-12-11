// Pixel bounds refer to the rectified photographs already bundled with the drive.
// Image X increases to the north. Offsets are measured out from the wall, in metres.
const PROFILES = {
  avalon: {
    size: [768,472],
    windows: [
      [75,111,169,210], [247,108,344,207], [430,102,533,205], [625,98,729,201],
      [78,300,171,395], [249,296,351,398], [433,296,533,399], [635,299,733,400],
    ],
    raised: [
      [0,86,768,101,.26], [0,212,768,221,.20],
      [0,280,768,293,.28], [0,400,768,413,.23],
    ],
  },
  beacon: {
    size: [768,604],
    windows: [
      [19,28,125,114], [19,183,123,271], [19,340,122,426],
      [340,59,379,137], [438,69,482,144], [346,204,389,280],
      [445,210,503,290], [348,350,386,425], [446,358,488,433],
      [663,87,744,169], [665,224,748,300], [676,360,756,434],
    ],
    raised: [
      [160,0,205,507,.17], [242,0,269,506,.12], [572,0,633,509,.17],
      [322,504,554,591,.18],
    ],
  },
  'beacon-wing': {
    size: [480,430],
    windows: [[198,23,357,140], [193,254,354,383]],
    raised: [[0,154,480,174,.16], [0,207,480,227,.13]],
  },
  colony: {
    size: [768,560],
    windows: [
      [23,140,198,226], [273,144,307,226], [454,145,497,229], [566,134,742,228],
      [23,327,154,419], [258,326,304,419], [431,325,486,417], [564,319,736,415],
    ],
    raised: [
      [312,0,425,472,.47], [178,469,552,560,.39],
      [0,112,768,130,.24], [0,293,768,310,.27], [0,419,768,434,.19],
    ],
  },
};

// One mesh with two material groups keeps the photo in register as the camera
// passes obliquely. The deeper panes expose real jambs and sills at grazing angles.
export function facadeRelief(THREE, photo, width, height) {
  const profile = PROFILES[photo];
  if (!profile) return null;
  const [imageWidth,imageHeight] = profile.size;
  const sections = [
    ...profile.windows.map(bounds => [...bounds,-.27]),
    ...profile.raised,
  ];
  const edges = (limit, first, last) => [...new Set([
    0, limit, ...sections.flatMap(section => [section[first],section[last]]),
  ])].sort((a,b) => a-b);
  const x = edges(imageWidth,0,2);
  const y = edges(imageHeight,1,3);
  const depths = y.slice(0,-1).map((top,row) => x.slice(0,-1).map((left,col) => {
    const u = (left + x[col+1]) / 2;
    const v = (top + y[row+1]) / 2;
    return sections.find(([l,t,r,b]) => u > l && u < r && v > t && v < b)?.[4] ?? 0;
  }));

  const faces = [], reveals = [];
  function quad(target, corners) {
    for (const i of [0,1,2,0,2,3]) target.push(corners[i]);
  }
  depths.forEach((cols,row) => cols.forEach((depth,col) => {
    const corners = [
      [x[col],y[row+1],depth], [x[col+1],y[row+1],depth],
      [x[col+1],y[row],depth], [x[col],y[row],depth],
    ];
    quad(faces,corners);
    const neighbors = [depths[row+1]?.[col],cols[col+1],depths[row-1]?.[col],cols[col-1]];
    neighbors.forEach((offset,edge) => {
      const back = offset ?? -.40;
      if (back >= depth) return;
      const a = corners[edge], b = corners[(edge+1)%4];
      quad(reveals,[a,[a[0],a[1],back],[b[0],b[1],back],b]);
    });
  }));

  const positions = [], uv = [];
  for (const [px,py,depth] of [...faces,...reveals]) {
    const u = px / imageWidth, v = 1 - py / imageHeight;
    positions.push((u-.5)*width,(v-.5)*height,depth);
    uv.push(u,v);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position',new THREE.Float32BufferAttribute(positions,3));
  geometry.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  geometry.computeVertexNormals();
  geometry.addGroup(0,faces.length,0);
  geometry.addGroup(faces.length,reveals.length,1);
  return geometry;
}
