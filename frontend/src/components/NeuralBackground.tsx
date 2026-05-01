import { useEffect, useRef } from 'react';

interface Node {
  x: number;
  y: number;
  vx: number;
  vy: number;
  radius: number;
  phase: number;
  type: 'hub' | 'node';
}

interface Pulse {
  fromIdx: number;
  toIdx: number;
  progress: number;
  speed: number;
  color: string;
}

const CYAN   = '0, 212, 255';
const PURPLE = '168, 85, 247';
const BLUE   = '59, 130, 246';

const MAX_DIST   = 190;
const MAX_PULSES = 18;

function dist(a: Node, b: Node) {
  return Math.hypot(a.x - b.x, a.y - b.y);
}

export default function NeuralBackground() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animId: number;
    let nodes: Node[]  = [];
    let pulses: Pulse[] = [];

    const resize = () => {
      canvas.width  = canvas.offsetWidth;
      canvas.height = canvas.offsetHeight;
      initNodes();
    };

    const initNodes = () => {
      const area  = canvas.width * canvas.height;
      const count = Math.max(22, Math.min(Math.floor(area / 15000), 65));
      nodes = Array.from({ length: count }, (_, i) => ({
        x:      Math.random() * canvas.width,
        y:      Math.random() * canvas.height,
        vx:     (Math.random() - 0.5) * 0.35,
        vy:     (Math.random() - 0.5) * 0.35,
        radius: Math.random() * 2 + 1.5,
        phase:  Math.random() * Math.PI * 2,
        type:   i < count * 0.15 ? 'hub' : 'node',
      }));
    };

    const draw = () => {
      const W = canvas.width;
      const H = canvas.height;
      ctx.clearRect(0, 0, W, H);

      // ── move nodes ─────────────────────────────────────────────────────────
      nodes.forEach(n => {
        n.x += n.vx;
        n.y += n.vy;
        if (n.x < 0 || n.x > W) n.vx *= -1;
        if (n.y < 0 || n.y > H) n.vy *= -1;
        n.phase += 0.018;
      });

      // ── connections ────────────────────────────────────────────────────────
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const d = dist(nodes[i], nodes[j]);
          if (d >= MAX_DIST) continue;

          const t      = 1 - d / MAX_DIST;
          const alpha  = t * 0.28;
          const color  = nodes[i].type === 'hub' || nodes[j].type === 'hub' ? CYAN : PURPLE;

          ctx.beginPath();
          ctx.moveTo(nodes[i].x, nodes[i].y);
          ctx.lineTo(nodes[j].x, nodes[j].y);
          ctx.strokeStyle = `rgba(${color}, ${alpha})`;
          ctx.lineWidth   = nodes[i].type === 'hub' ? 0.9 : 0.55;
          ctx.stroke();
        }
      }

      // ── spawn pulses ────────────────────────────────────────────────────────
      if (Math.random() < 0.045 && pulses.length < MAX_PULSES) {
        const i = Math.floor(Math.random() * nodes.length);
        let best = -1, bestD = Infinity;
        for (let j = 0; j < nodes.length; j++) {
          if (j === i) continue;
          const d = dist(nodes[i], nodes[j]);
          if (d < MAX_DIST && d < bestD) { bestD = d; best = j; }
        }
        if (best >= 0) {
          const colors = [`rgb(${CYAN})`, `rgb(${PURPLE})`, `rgb(${BLUE})`];
          pulses.push({
            fromIdx:  i,
            toIdx:    best,
            progress: 0,
            speed:    0.012 + Math.random() * 0.012,
            color:    colors[Math.floor(Math.random() * colors.length)],
          });
        }
      }

      // ── draw pulses ─────────────────────────────────────────────────────────
      pulses = pulses.filter(p => {
        p.progress += p.speed;
        const from = nodes[p.fromIdx];
        const to   = nodes[p.toIdx];
        const px   = from.x + (to.x - from.x) * p.progress;
        const py   = from.y + (to.y - from.y) * p.progress;

        const g = ctx.createRadialGradient(px, py, 0, px, py, 7);
        g.addColorStop(0, p.color.replace('rgb', 'rgba').replace(')', ', 1)'));
        g.addColorStop(1, p.color.replace('rgb', 'rgba').replace(')', ', 0)'));
        ctx.beginPath();
        ctx.arc(px, py, 7, 0, Math.PI * 2);
        ctx.fillStyle = g;
        ctx.fill();

        return p.progress < 1;
      });

      // ── draw nodes ──────────────────────────────────────────────────────────
      nodes.forEach(n => {
        const pulse = Math.sin(n.phase) * 0.35 + 0.65;
        const isHub = n.type === 'hub';
        const color = isHub ? CYAN : PURPLE;
        const size  = isHub ? n.radius * 1.6 : n.radius;
        const glow  = isHub ? size * 5 : size * 3.5;

        const g = ctx.createRadialGradient(n.x, n.y, 0, n.x, n.y, glow);
        g.addColorStop(0, `rgba(${color}, ${pulse * (isHub ? 0.55 : 0.38)})`);
        g.addColorStop(1, `rgba(${color}, 0)`);
        ctx.beginPath();
        ctx.arc(n.x, n.y, glow, 0, Math.PI * 2);
        ctx.fillStyle = g;
        ctx.fill();

        ctx.beginPath();
        ctx.arc(n.x, n.y, size, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${color === CYAN ? '180, 240, 255' : '220, 180, 255'}, ${pulse})`;
        ctx.fill();
      });

      animId = requestAnimationFrame(draw);
    };

    const ro = new ResizeObserver(resize);
    ro.observe(canvas);
    resize();
    animId = requestAnimationFrame(draw);

    return () => {
      cancelAnimationFrame(animId);
      ro.disconnect();
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      style={{
        position:      'absolute',
        inset:         0,
        width:         '100%',
        height:        '100%',
        pointerEvents: 'none',
        zIndex:        0,
      }}
    />
  );
}
