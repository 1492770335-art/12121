"use strict";

// Independent finite-grid mass allocation. No imports from the inference code.
function enumerate(prefix1, prefix2) {
  const grid = [14.001, 17, 21, 23, 24, 24.001, 25, 31, 34, 36];
  const last = grid.length - 1;
  const joint = Array.from({length: grid.length}, () => new Uint8Array(grid.length));
  const residual = 100 - prefix1 - prefix2;
  for (let i = 0; i <= last; i++) {
    for (let j = i; j <= last; j++) {
      for (let x = 0; x <= residual; x++) {
        for (let y = 0; y <= residual - x; y++) {
          const total = prefix1 + prefix2 + x + y;
          const primary = prefix1 + x;
          const remaining = residual - x - y;
          for (let u = 0; u <= remaining; u++) {
            for (let v = 0; v <= remaining - u; v++) {
              const first0 = total >= 50 ? i : total + u + v >= 50 ? j : last;
              const first1 = primary >= 10 ? i : primary + u >= 10 ? j : last;
              joint[first0][first1] = 1;
            }
          }
        }
      }
    }
  }
  const projected0 = joint.map(row => row.some(Boolean));
  const projected1 = grid.map((_, j) => joint.some(row => row[j]));
  const result = {joint: {points: 0, actions: 0, largest: 0},
    product: {points: 0, actions: 0, largest: 0}};
  for (const [i, q0] of grid.entries()) {
    for (const [j, q1] of grid.entries()) {
      if (!(projected0[i] && projected1[j])) continue;
      const eligible = [q0 >= Math.max(q0, 21) - 3, 21 >= Math.max(q0, 21) - 3];
      const option = eligible[0] && (!eligible[1] || q1 > 34 || (q1 === 34 && q0 >= 21)) ? 0 : 1;
      const loss = Math.max(q1, 34) - (option === 0 ? q1 : 34);
      for (const type of joint[i][j] ? ["joint", "product"] : ["product"]) {
        result[type].points++;
        result[type].actions |= 1 << option;
        result[type].largest = Math.max(result[type].largest, loss);
      }
    }
  }
  return {prefix1, prefix2, ...result};
}

function verifyEnumeration() {
  const examples = [enumerate(4, 43), enumerate(3, 35)];
  if (examples[0].joint.points !== 55 || examples[0].product.points !== 100 ||
      examples[0].joint.actions !== 3 || examples[0].product.actions !== 3 ||
      Math.abs(examples[0].joint.largest - 9.999) > 1e-9 ||
      Math.abs(examples[0].product.largest - 19.999) > 1e-9 ||
      examples[1].joint.points !== 100 || examples[1].joint.largest !== examples[1].product.largest) {
    throw new Error("Independent enumeration disagrees with the reference cases");
  }
  return examples;
}

if (typeof module !== "undefined" && require.main === module) {
  process.stdout.write(JSON.stringify(verifyEnumeration(), null, 2) + "\n");
}
