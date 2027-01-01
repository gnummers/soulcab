// The New Year 2027 look: on until 31 January 2027 by the visitor's clock, then the page is its everyday self.
// Left out of the built site altogether when "new_year" is false in site.json.
(function () {
  if (new Date() >= new Date(2027, 1, 1)) return;
  document.documentElement.classList.add("ny");

  document.addEventListener("DOMContentLoaded", function () {
    var hero = document.querySelector(".home .hero");
    if (!hero) return;
    var canvas = document.createElement("canvas");
    canvas.className = "ny-sky";
    canvas.setAttribute("aria-hidden", "true");
    hero.insertBefore(canvas, hero.firstChild);
    var ctx = canvas.getContext("2d");
    if (!ctx) return;

    var COLOURS = ["#FFD766", "#FF7AC6", "#5FE3D0", "#C58BFF"], LIFE = 2400;
    var still = window.matchMedia("(prefers-reduced-motion: reduce)");
    var w = 0, h = 0, bursts = [], next = 0, turn = 0, frame = 0, inView = true;

    function size() {
      var k = Math.min(window.devicePixelRatio || 1, 2);
      w = hero.clientWidth;
      h = hero.clientHeight;
      canvas.width = w * k;
      canvas.height = h * k;
      ctx.setTransform(k, 0, 0, k, 0, 0);
    }

    // where the bursts go, as parts of the sky: beside the words on a wide screen, below them on a narrow one
    function place(x, y) { return w > 900 ? [w * (0.6 + x * 0.4), h * (0.08 + y * 0.84)] : [w * x, h * (0.72 + y * 0.24)]; }

    function burst(at, r, born) {
      var b = { x: at[0], y: at[1], r: r, born: born, c: COLOURS[turn++ % COLOURS.length], rays: [] };
      for (var i = 0; i < 18; i++) b.rays.push([(i + Math.random() * 0.4) * Math.PI / 9, (i % 2 ? 1 : 0.68) * (0.85 + Math.random() * 0.15)]);
      return b;
    }

    function draw(b, age) {
      var out = 1 - Math.pow(1 - age, 3), fall = age * age * b.r * 0.35;
      ctx.globalAlpha = Math.min(1, (1 - age) * 1.6) * 0.75;
      b.rays.forEach(function (ray) {
        var c = Math.cos(ray[0]), s = Math.sin(ray[0]), far = b.r * ray[1] * out, near = far * (0.35 + age * 0.4);
        ctx.strokeStyle = b.c;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(b.x + c * near, b.y + s * near + fall * 0.6);
        ctx.lineTo(b.x + c * far, b.y + s * far + fall);
        ctx.stroke();
        ctx.fillStyle = "#FFF6D6";
        ctx.beginPath();
        ctx.arc(b.x + c * far, b.y + s * far + fall, 2.2, 0, 7);
        ctx.fill();
      });
      ctx.globalAlpha = 1;
    }

    function picture() {   // for visitors who asked for less motion: one still sky
      ctx.clearRect(0, 0, w, h);
      turn = 0;
      [[0.05, 0.1, 54], [0.86, 0.14, 76], [0.94, 0.84, 50], [0.1, 0.9, 44]].forEach(function (p) { draw(burst(place(p[0], p[1]), p[2], 0), 0.45); });
    }

    function tick(now) {
      frame = 0;
      ctx.clearRect(0, 0, w, h);
      bursts = bursts.filter(function (b) { return now - b.born < LIFE; });
      if (now >= next) {
        bursts.push(burst(place(Math.random(), Math.random()), 50 + Math.random() * 60, now));
        next = now + 700 + Math.random() * 900;
      }
      bursts.forEach(function (b) { draw(b, (now - b.born) / LIFE); });
      run();
    }

    function run() {
      if (!frame && inView && !document.hidden && !still.matches) frame = requestAnimationFrame(tick);
    }

    function start() {
      size();
      if (still.matches) picture(); else run();
    }

    window.addEventListener("resize", start);
    document.addEventListener("visibilitychange", run);
    if (still.addEventListener) still.addEventListener("change", start);
    if ("IntersectionObserver" in window) new IntersectionObserver(function (e) { inView = e[e.length - 1].isIntersecting; run(); }).observe(hero);
    start();
  });
})();
