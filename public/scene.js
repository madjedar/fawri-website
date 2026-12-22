(function () {
  const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const root = document.documentElement;

  // 1) Cursor-tracking frosted light veil
  let mx = window.innerWidth * 0.5;
  let my = window.innerHeight * 0.28;
  let tx = mx;
  let ty = my;
  let rafLight = 0;

  function stepLight() {
    mx += (tx - mx) * 0.14;
    my += (ty - my) * 0.14;
    root.style.setProperty("--mx", `${mx.toFixed(1)}px`);
    root.style.setProperty("--my", `${my.toFixed(1)}px`);
    if (Math.abs(tx - mx) > 0.4 || Math.abs(ty - my) > 0.4) {
      rafLight = requestAnimationFrame(stepLight);
    } else {
      rafLight = 0;
    }
  }

  window.addEventListener(
    "pointermove",
    (e) => {
      tx = e.clientX;
      ty = e.clientY;
      if (!rafLight) rafLight = requestAnimationFrame(stepLight);
    },
    { passive: true }
  );

  // 2) Live 3D floating silver orbs & light filaments on <canvas>
  const canvas = document.getElementById("bg-canvas");
  if (canvas && !reduced) {
    const ctx = canvas.getContext("2d");
    let w = 0;
    let h = 0;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);

    function resize() {
      w = window.innerWidth;
      h = window.innerHeight;
      canvas.width = Math.floor(w * dpr);
      canvas.height = Math.floor(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    resize();
    window.addEventListener("resize", resize);

    const nodes = Array.from({ length: 34 }, (_, i) => {
      const angle = (i / 34) * Math.PI * 2;
      return {
        x: Math.cos(angle) * (0.4 + Math.random() * 0.9),
        y: (Math.random() - 0.5) * 1.4,
        z: Math.sin(angle) * (0.4 + Math.random() * 0.9),
        r: 1.6 + Math.random() * 3.8,
        speed: 0.00025 + Math.random() * 0.00045,
        ice: i % 5 === 0,
      };
    });

    let t = 0;
    function frame() {
      t += 1;
      ctx.clearRect(0, 0, w, h);
      const px = (mx / Math.max(w, 1) - 0.5) * 0.4;
      const py = (my / Math.max(h, 1) - 0.5) * 0.25;
      const cx = w * 0.5;
      const cy = h * 0.42;
      const fov = Math.min(w, h) * 0.68;

      const projected = [];
      for (const n of nodes) {
        const a = t * n.speed * 18 + px * 1.8;
        const cosA = Math.cos(a);
        const sinA = Math.sin(a);
        const rx = n.x * cosA - n.z * sinA;
        const rz = n.x * sinA + n.z * cosA + 2.4;
        const ry = n.y + Math.sin(t * 0.012 + n.x * 3) * 0.08 + py;
        const scale = fov / Math.max(0.6, rz);
        const sx = cx + rx * scale;
        const sy = cy + ry * scale * 0.65;
        const alpha = Math.max(0.12, Math.min(0.85, (3.2 - rz) * 0.42));
        projected.push({ sx, sy, rad: n.r * (scale / 300), alpha, ice: n.ice });
      }

      // Soft silver-glass depth connections
      ctx.lineWidth = 0.7;
      for (let i = 0; i < projected.length; i++) {
        for (let j = i + 1; j < projected.length; j++) {
          const p1 = projected[i];
          const p2 = projected[j];
          const dx = p1.sx - p2.sx;
          const dy = p1.sy - p2.sy;
          const dist = Math.hypot(dx, dy);
          if (dist < 140) {
            const lineAlpha = (1 - dist / 140) * 0.16;
            ctx.strokeStyle = p1.ice || p2.ice
              ? `rgba(103, 215, 230, ${lineAlpha.toFixed(3)})`
              : `rgba(255, 255, 255, ${lineAlpha.toFixed(3)})`;
            ctx.beginPath();
            ctx.moveTo(p1.sx, p1.sy);
            ctx.lineTo(p2.sx, p2.sy);
            ctx.stroke();
          }
        }
      }

      // Floating specular pearls
      for (const p of projected) {
        const g = ctx.createRadialGradient(p.sx, p.sy, 0, p.sx, p.sy, p.rad * 3.2);
        if (p.ice) {
          g.addColorStop(0, `rgba(220, 250, 255, ${p.alpha.toFixed(3)})`);
          g.addColorStop(0.35, `rgba(103, 215, 230, ${(p.alpha * 0.55).toFixed(3)})`);
          g.addColorStop(1, "rgba(103, 215, 230, 0)");
        } else {
          g.addColorStop(0, `rgba(255, 255, 255, ${p.alpha.toFixed(3)})`);
          g.addColorStop(0.45, `rgba(210, 224, 235, ${(p.alpha * 0.4).toFixed(3)})`);
          g.addColorStop(1, "rgba(255, 255, 255, 0)");
        }
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(p.sx, p.sy, p.rad * 3.2, 0, Math.PI * 2);
        ctx.fill();
      }
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  // 3) 3D Perspective Tilt + Specular Glint on Glass Cards
  if (!reduced) {
    document.addEventListener(
      "pointermove",
      (e) => {
        const card = e.target.closest ? e.target.closest(".tilt-3d") : null;
        if (!card) return;
        const rect = card.getBoundingClientRect();
        const px = (e.clientX - rect.left) / Math.max(rect.width, 1);
        const py = (e.clientY - rect.top) / Math.max(rect.height, 1);
        const deg = card.classList.contains("mini-bar-card") ? 6.5 : 8;
        const rx = ((0.5 - py) * 2 * deg).toFixed(2);
        const ry = ((px - 0.5) * 2 * deg).toFixed(2);
        card.style.setProperty("--lx", `${(px * 100).toFixed(1)}%`);
        card.style.setProperty("--ly", `${(py * 100).toFixed(1)}%`);
        card.style.transform = `perspective(1050px) rotateX(${rx}deg) rotateY(${ry}deg) translateZ(8px)`;
        card.classList.add("is-tilting");
      },
      { passive: true }
    );
    document.addEventListener(
      "pointerout",
      (e) => {
        const card = e.target.closest ? e.target.closest(".tilt-3d") : null;
        if (!card || (e.relatedTarget && card.contains(e.relatedTarget))) return;
        card.style.transform = "";
        card.classList.remove("is-tilting");
      },
      { passive: true }
    );
  }

  // 4) Luminous Frost Click Burst & Inner Button Ripple
  if (!reduced) {
    document.addEventListener(
      "pointerdown",
      (e) => {
        const burst = document.createElement("span");
        burst.className = "fx-burst";
        burst.style.left = `${e.clientX}px`;
        burst.style.top = `${e.clientY}px`;
        document.body.appendChild(burst);
        setTimeout(() => burst.remove(), 700);

        const host = e.target.closest ? e.target.closest(".btn, .sample-btn, .nav-link, .hash-chip") : null;
        if (host) {
          const rect = host.getBoundingClientRect();
          const ripple = document.createElement("span");
          ripple.className = "fx-ripple";
          const sz = Math.max(rect.width, rect.height) * 1.5;
          ripple.style.width = `${sz}px`;
          ripple.style.height = `${sz}px`;
          ripple.style.left = `${e.clientX - rect.left - sz / 2}px`;
          ripple.style.top = `${e.clientY - rect.top - sz / 2}px`;
          host.classList.add("fx-host");
          host.appendChild(ripple);
          setTimeout(() => ripple.remove(), 640);
        }
      },
      { passive: true }
    );
  }

  // 5) Scroll 3D Reveal
  const io = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          entry.target.classList.add("in");
          io.unobserve(entry.target);
        }
      }
    },
    { threshold: 0.14 }
  );
  document.querySelectorAll(".reveal").forEach((el) => io.observe(el));
})();
