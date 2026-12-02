/**
 * Alligator gar – animation set builder for Blockbench (GeckoLib format).
 *
 * Evaluation target: Blockbench's plugin/eval context (the MCP `risky_eval`
 * runs it). It rebuilds all animations on the currently open alligator_gar
 * project: swim, swim_fast, idle, bite, lunge, eat, turn, death.
 *
 * Design notes
 *  - The trailing-chain loops are sampled sine waves with a phase offset per
 *    bone, which gives a travelling wave instead of a rigid wag.
 *  - One-off actions (bite/lunge/eat/death) use explicit pose keys so the
 *    timing of the snap, the recoil and the settle is authored, not derived.
 *  - Rotations are Blockbench bone-local degrees: X = pitch, Y = yaw, Z = roll.
 *    The jaw bone hangs under pivot (0, 8.8, -16), so a NEGATIVE X rotation
 *    drops the lower jaw (opens the mouth).
 *  - Every animation's length is snapped to its last keyframe so GeckoLib does
 *    not truncate the tail of the clip.
 */
(() => {
  Animation.all.slice().forEach(a => a.remove());

  const bone = name => {
    const g = Group.all.find(x => x.name === name);
    if (!g) throw new Error('missing bone: ' + name);
    return g;
  };

  const add = (anim, boneName, channel, keys) => {
    const an = anim.getBoneAnimator(bone(boneName));
    keys.forEach(k => {
      an.addKeyframe({
        time: +k[0].toFixed(3),
        channel,
        data_points: [{ x: k[1], y: k[2], z: k[3] }],
        interpolation: 'catmullrom'
      });
    });
  };

  // sampled sine wave on one axis
  const wave = (anim, boneName, axis, amp, phase, length, steps, bias) => {
    const keys = [];
    for (let i = 0; i <= steps; i++) {
      const t = length * i / steps;
      const v = (bias || 0) + amp * Math.sin((i / steps) * Math.PI * 2 + phase);
      keys.push(axis === 'x' ? [t, v, 0, 0] : axis === 'y' ? [t, 0, v, 0] : [t, 0, 0, v]);
    }
    add(anim, boneName, 'rotation', keys);
  };

  const anim = (name, loop, length) =>
    new Animation({ name: 'animation.alligator_gar.' + name, loop, length }).add();

  // ---- 1. swim (2.4 s, loop) --------------------------------------------
  {
    const a = anim('swim', 'loop', 2.4);
    wave(a, 'body', 'y', 3, 0, 2.4, 8);
    wave(a, 'head', 'y', -1.5, Math.PI * 0.8, 2.4, 8);
    wave(a, 'tail_1', 'y', 7, Math.PI * 0.45, 2.4, 8);
    wave(a, 'tail_2', 'y', 12, Math.PI * 0.9, 2.4, 8);
    wave(a, 'tail_fin', 'y', 16, Math.PI * 1.35, 2.4, 8);
    wave(a, 'tail_fin', 'z', 4, Math.PI * 0.4, 2.4, 8);
    wave(a, 'pectoral_left', 'z', 9, 0, 2.4, 8, -6);
    wave(a, 'pectoral_right', 'z', -9, 0, 2.4, 8, 6);
    wave(a, 'pelvic_left', 'z', 5, Math.PI, 2.4, 8, -6);
    wave(a, 'pelvic_right', 'z', -5, Math.PI, 2.4, 8, 6);
    wave(a, 'dorsal_fin', 'z', 3, Math.PI * 0.5, 2.4, 8);
    wave(a, 'anal_fin', 'z', -3, Math.PI * 0.5, 2.4, 8);
    wave(a, 'body', 'z', 1.5, 0, 2.4, 8);
  }

  // ---- 2. swim_fast (1.0 s, loop) ---------------------------------------
  {
    const a = anim('swim_fast', 'loop', 1.0);
    wave(a, 'body', 'y', 5, 0, 1.0, 8);
    wave(a, 'head', 'y', -2.5, Math.PI * 0.8, 1.0, 8);
    wave(a, 'tail_1', 'y', 11, Math.PI * 0.45, 1.0, 8);
    wave(a, 'tail_2', 'y', 18, Math.PI * 0.9, 1.0, 8);
    wave(a, 'tail_fin', 'y', 24, Math.PI * 1.35, 1.0, 8);
    wave(a, 'tail_fin', 'z', 6, Math.PI * 0.4, 1.0, 8);
    wave(a, 'pectoral_left', 'z', 16, 0, 1.0, 8, -22);
    wave(a, 'pectoral_right', 'z', -16, 0, 1.0, 8, 22);
    wave(a, 'pelvic_left', 'z', 8, Math.PI, 1.0, 8, -14);
    wave(a, 'pelvic_right', 'z', -8, Math.PI, 1.0, 8, 14);
    wave(a, 'body', 'z', 2.5, 0, 1.0, 8);
    wave(a, 'body', 'x', 1.5, 0, 1.0, 8);
  }

  // ---- 3. idle (6 s, loop) ----------------------------------------------
  {
    const a = anim('idle', 'loop', 6.0);
    add(a, 'body', 'position', [[0, 0, 0, 0], [1.5, 0, 0.5, 0], [3, 0, 0, 0], [4.5, 0, -0.5, 0], [6, 0, 0, 0]]);
    wave(a, 'body', 'y', 1.2, 0, 6, 6);
    wave(a, 'tail_1', 'y', 3.5, Math.PI * 0.5, 6, 6);
    wave(a, 'tail_2', 'y', 5, Math.PI * 0.9, 6, 6);
    wave(a, 'tail_fin', 'y', 6, Math.PI * 1.3, 6, 6);
    wave(a, 'head', 'y', -1, Math.PI * 0.3, 6, 6);
    wave(a, 'jaw', 'x', -3, Math.PI * 0.2, 4, 4, -1);
    wave(a, 'pectoral_left', 'z', 6, 0, 2, 4, -10);
    wave(a, 'pectoral_right', 'z', -6, 0, 2, 4, 10);
    wave(a, 'dorsal_fin', 'z', 2, Math.PI, 3, 4);
    wave(a, 'anal_fin', 'z', -2, Math.PI, 3, 4);
  }

  // ---- 4. bite (0.9 s, once) --------------------------------------------
  {
    const a = anim('bite', 'once', 0.9);
    add(a, 'jaw', 'rotation', [[0, 0, 0, 0], [0.22, -34, 0, 0], [0.34, -30, 0, 0], [0.46, 0, 0, 0], [0.60, -8, 0, 0], [0.78, 0, 0, 0], [0.9, 0, 0, 0]]);
    add(a, 'head', 'rotation', [[0, 0, 0, 0], [0.22, -5, 0, 0], [0.46, 6, 0, 0], [0.9, 0, 0, 0]]);
    add(a, 'body', 'rotation', [[0, 0, 0, 0], [0.30, -2.5, 0, 0], [0.55, 2, 0, 0], [0.9, 0, 0, 0]]);
    add(a, 'snout', 'rotation', [[0, 0, 0, 0], [0.22, 4, 0, 0], [0.46, -2, 0, 0], [0.9, 0, 0, 0]]);
    add(a, 'tail_1', 'rotation', [[0, 0, 0, 0], [0.3, 0, 6, 0], [0.6, 0, -4, 0], [0.9, 0, 0, 0]]);
  }

  // ---- 5. lunge (1.4 s, once) -------------------------------------------
  {
    const a = anim('lunge', 'once', 1.4);
    add(a, 'body', 'rotation', [[0, 0, 0, 0], [0.25, 6, 0, 0], [0.55, -9, 0, 0], [0.9, -3, 0, 0], [1.4, 0, 0, 0]]);
    add(a, 'body', 'position', [[0, 0, 0, 0], [0.25, 1, 0, 0], [0.55, -1.5, 0, 0], [1.4, 0, 0, 0]]);
    add(a, 'head', 'rotation', [[0, 0, 0, 0], [0.25, 8, 0, 0], [0.5, -10, 0, 0], [0.85, -4, 0, 0], [1.4, 0, 0, 0]]);
    add(a, 'jaw', 'rotation', [[0, 0, 0, 0], [0.30, -42, 0, 0], [0.52, -38, 0, 0], [0.62, 2, 0, 0], [1.0, -6, 0, 0], [1.25, 0, 0, 0]]);
    add(a, 'tail_1', 'rotation', [[0, 0, 0, 0], [0.2, 0, 16, 0], [0.5, 0, -12, 0], [0.9, 0, 6, 0], [1.4, 0, 0, 0]]);
    add(a, 'tail_2', 'rotation', [[0, 0, 0, 0], [0.25, 0, 20, 0], [0.55, 0, -16, 0], [0.95, 0, 8, 0], [1.4, 0, 0, 0]]);
    add(a, 'tail_fin', 'rotation', [[0, 0, 0, 0], [0.3, 0, 24, 0], [0.6, 0, -18, 0], [1.0, 0, 9, 0], [1.4, 0, 0, 0]]);
    add(a, 'pectoral_left', 'rotation', [[0, 0, 0, -8], [0.3, 0, 0, -32], [0.65, 0, 0, -18], [1.4, 0, 0, -8]]);
    add(a, 'pectoral_right', 'rotation', [[0, 0, 0, 8], [0.3, 0, 0, 32], [0.65, 0, 0, 18], [1.4, 0, 0, 8]]);
  }

  // ---- 6. eat (2.2 s, once) ---------------------------------------------
  {
    const a = anim('eat', 'once', 2.2);
    add(a, 'jaw', 'rotation', [[0, 0, 0, 0], [0.25, -14, 0, 0], [0.45, -2, 0, 0], [0.65, -13, 0, 0], [0.85, -2, 0, 0], [1.05, -12, 0, 0], [1.25, -2, 0, 0], [1.45, -9, 0, 0], [1.65, -2, 0, 0], [2.2, 0, 0, 0]]);
    add(a, 'head', 'rotation', [[0, 0, 0, 0], [0.45, -4, 0, 0], [0.85, 2, 0, 0], [1.25, -3, 0, 0], [1.65, 1, 0, 0], [2.2, 0, 0, 0]]);
    add(a, 'body', 'position', [[0, 0, 0, 0], [0.45, -0.6, 0, 0], [0.85, 0, 0, 0], [1.25, -0.6, 0, 0], [2.2, 0, 0, 0]]);
    add(a, 'snout', 'rotation', [[0, 0, 0, 0], [0.25, 3, 0, 0], [0.45, 0, 0, 0], [0.65, 3, 0, 0], [2.2, 0, 0, 0]]);
    add(a, 'tail_1', 'rotation', [[0, 0, 0, 0], [0.6, 0, 4, 0], [1.3, 0, -4, 0], [2.2, 0, 0, 0]]);
    add(a, 'pectoral_left', 'rotation', [[0, 0, 0, -10], [0.5, 0, 0, -16], [1.4, 0, 0, -8], [2.2, 0, 0, -10]]);
    add(a, 'pectoral_right', 'rotation', [[0, 0, 0, 10], [0.5, 0, 0, 16], [1.4, 0, 0, 8], [2.2, 0, 0, 10]]);
  }

  // ---- 7. turn (1.8 s, loop) --------------------------------------------
  {
    const a = anim('turn', 'loop', 1.8);
    add(a, 'body', 'rotation', [[0, 0, 0, -6], [0.45, 0, 5, -10], [0.9, 0, 0, -6], [1.35, 0, -5, -2], [1.8, 0, 0, -6]]);
    add(a, 'head', 'rotation', [[0, 0, 0, 0], [0.45, 0, 9, 0], [0.9, 0, 0, 0], [1.35, 0, -9, 0], [1.8, 0, 0, 0]]);
    add(a, 'tail_1', 'rotation', [[0, 0, 0, 8], [0.45, 0, -9, 12], [0.9, 0, 0, 8], [1.35, 0, 9, 4], [1.8, 0, 0, 8]]);
    add(a, 'tail_2', 'rotation', [[0, 0, 0, 10], [0.45, 0, -12, 14], [0.9, 0, 0, 10], [1.35, 0, 12, 6], [1.8, 0, 0, 10]]);
    add(a, 'tail_fin', 'rotation', [[0, 0, 0, 12], [0.45, 0, -14, 16], [0.9, 0, 0, 12], [1.35, 0, 14, 8], [1.8, 0, 0, 12]]);
    add(a, 'pectoral_left', 'rotation', [[0, 0, 0, -18], [0.9, 0, 0, -6], [1.8, 0, 0, -18]]);
    add(a, 'pectoral_right', 'rotation', [[0, 0, 0, 6], [0.9, 0, 0, 26], [1.8, 0, 0, 6]]);
    add(a, 'pelvic_left', 'rotation', [[0, 0, 0, -10], [0.9, 0, 0, -20], [1.8, 0, 0, -10]]);
    add(a, 'pelvic_right', 'rotation', [[0, 0, 0, 10], [0.9, 0, 0, 20], [1.8, 0, 0, 10]]);
  }

  // ---- 8. death (2.6 s, once) -------------------------------------------
  {
    const a = anim('death', 'once', 2.6);
    add(a, 'body', 'rotation', [[0, 0, 0, 0], [0.7, -6, 0, 45], [1.5, 4, 0, 130], [2.2, 6, 0, 172], [2.6, 6, 0, 178]]);
    add(a, 'body', 'position', [[0, 0, 0, 0], [0.7, -0.5, 0, 0], [1.5, -2, 0, 0], [2.2, -4, 0, 0], [2.6, -4.5, 0, 0]]);
    add(a, 'head', 'rotation', [[0, 0, 0, 0], [0.9, 6, 0, 0], [1.8, 12, 0, 0], [2.6, 14, 0, 0]]);
    add(a, 'jaw', 'rotation', [[0, 0, 0, 0], [0.9, -10, 0, 0], [1.6, -16, 0, 0], [2.6, -12, 0, 0]]);
    add(a, 'tail_1', 'rotation', [[0, 0, 0, 0], [0.9, 0, 8, 0], [1.8, 0, -6, 0], [2.6, 0, 2, 0]]);
    add(a, 'tail_2', 'rotation', [[0, 0, 0, 0], [1.0, 0, 12, 0], [1.9, 0, -8, 0], [2.6, 0, 3, 0]]);
    add(a, 'tail_fin', 'rotation', [[0, 0, 0, 0], [1.1, 0, 16, 0], [2.0, 0, -10, 0], [2.6, 0, 4, 0]]);
    add(a, 'pectoral_left', 'rotation', [[0, 0, 0, -8], [1.2, 0, 0, -30], [2.6, 0, 0, -34]]);
    add(a, 'pectoral_right', 'rotation', [[0, 0, 0, 8], [1.2, 0, 0, 30], [2.6, 0, 0, 34]]);
    add(a, 'dorsal_fin', 'rotation', [[0, 0, 0, 0], [1.4, 0, 0, 18], [2.6, 0, 0, 24]]);
    add(a, 'anal_fin', 'rotation', [[0, 0, 0, 0], [1.4, 0, 0, -18], [2.6, 0, 0, -24]]);
  }

  // ---- snap every clip's length onto its own last keyframe ---------------
  // Keys are quantised to the 24 fps timeline on export, so the length must be
  // the ceiling of that quantised time or GeckoLib truncates the last pose.
  const report = [];
  Animation.all.forEach(a => {
    let maxT = 0;
    Object.values(a.animators).forEach(an => an.keyframes.forEach(k => { maxT = Math.max(maxT, k.time); }));
    const snapped = Math.ceil(maxT * 24 - 1e-6) / 24;
    a.length = +snapped.toFixed(4);
    report.push({ name: a.name, length: a.length, loop: a.loop, bones: Object.keys(a.animators).length });
  });
  return { animations: report };
})();
