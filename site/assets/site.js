(function () {
  'use strict';

  // Menú móvil
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.getElementById('nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('is-open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && nav.classList.contains('is-open')) {
        nav.classList.remove('is-open');
        toggle.setAttribute('aria-expanded', 'false');
        toggle.focus();
      }
    });
  }

  // Filtro del catálogo de formación
  var filters = document.querySelector('[data-filters]');
  if (filters) {
    var buttons = filters.querySelectorAll('button');
    var courses = document.querySelectorAll('[data-level]');
    buttons.forEach(function (b) {
      b.addEventListener('click', function () {
        var f = b.getAttribute('data-filter');
        buttons.forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
        courses.forEach(function (c) {
          c.hidden = !(f === 'todos' || c.getAttribute('data-level') === f);
        });
      });
    });
  }

  // Preselección del perfil desde la URL (?perfil=ayuntamiento)
  var params = new URLSearchParams(window.location.search);
  var perfil = params.get('perfil');
  if (perfil) {
    var radio = document.querySelector('input[name="perfil"][value="' + perfil.replace(/[^a-z-]/g, '') + '"]');
    if (radio) radio.checked = true;
  }
  var asunto = params.get('asunto');
  if (asunto) {
    var msg = document.getElementById('c-mensaje');
    if (msg && !msg.value) msg.value = asunto.slice(0, 200) + '\n\n';
  }

  // Envío de formularios a la API de la web (Azure Function /api/contacto)
  function fallbackText(data) {
    var lines = [];
    Object.keys(data).forEach(function (k) {
      if (k !== 'web' && data[k]) lines.push(k + ': ' + data[k]);
    });
    return lines.join('\n');
  }

  document.querySelectorAll('form[data-api]').forEach(function (form) {
    var out = form.querySelector('.form-msg');
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      if (!form.reportValidity()) return;
      var fd = new FormData(form);
      var data = {};
      fd.forEach(function (v, k) { data[k] = String(v).trim(); });
      if (form._extra) { Object.assign(data, form._extra()); }
      if (data.web) return; // campo trampa para bots
      var btn = form.querySelector('button[type="submit"]');
      btn.disabled = true;
      var label = btn.textContent;
      btn.textContent = 'Enviando…';
      fetch(form.getAttribute('data-api'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
      }).then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        out.hidden = false;
        out.className = 'form-msg ok';
        out.textContent = form.getAttribute('data-ok') || 'Recibido. Te respondemos en dos días laborables.';
        form.querySelectorAll('input:not([type=radio]):not([type=checkbox]), textarea').forEach(function (i) { i.value = ''; });
      }).catch(function () {
        out.hidden = false;
        out.className = 'form-msg err';
        out.innerHTML = '';
        var p = document.createElement('p');
        p.innerHTML = 'No hemos podido enviar el formulario desde aquí. Escríbenos a <code>hola@talent-ia.com</code> con este texto:';
        var ta = document.createElement('textarea');
        ta.readOnly = true;
        ta.rows = 5;
        ta.style.cssText = 'width:100%;margin-top:10px;font:inherit;padding:10px;border:1px solid var(--stone);border-radius:3px;background:var(--paper)';
        ta.value = fallbackText(data);
        ta.addEventListener('focus', function () { ta.select(); });
        out.appendChild(p);
        out.appendChild(ta);
      }).finally(function () {
        btn.disabled = false;
        btn.textContent = label;
      });
    });
  });

  // Diagnóstico 360°
  var quiz = document.getElementById('quiz');
  if (quiz) {
    var DIMS = JSON.parse(document.getElementById('dims').textContent);
    var result = document.getElementById('resultado');
    var sendForm = document.getElementById('enviar-diagnostico');
    var last = null;

    quiz.addEventListener('submit', function (e) {
      e.preventDefault();
      var scores = [];
      var missing = null;
      DIMS.forEach(function (d, i) {
        var el = quiz.querySelector('input[name="d' + i + '"]:checked');
        if (!el && missing === null) missing = i;
        scores.push(el ? Number(el.value) : 0);
      });
      if (missing !== null) {
        var fs = quiz.querySelectorAll('fieldset')[missing];
        fs.scrollIntoView({ behavior: 'smooth', block: 'center' });
        fs.querySelector('input').focus({ preventScroll: true });
        return;
      }
      var total = Math.round(scores.reduce(function (a, b) { return a + b; }, 0) / (DIMS.length * 3) * 100);
      var level = total < 35 ? ['Punto de partida', 'Hay trabajo de base antes de sumar IA. La buena noticia: los primeros pasos son baratos y rápidos.']
        : total < 60 ? ['En marcha', 'Tienes piezas útiles. Toca ordenar prioridades y elegir dos o tres casos de uso medibles.']
        : total < 80 ? ['Avanzado', 'La base es sólida. El salto está en escalar lo que funciona y medirlo bien.']
        : ['Preparado', 'Tu organización puede abordar proyectos de IA más ambiciosos con riesgo bajo.'];
      var order = scores.map(function (s, i) { return [s, i]; }).sort(function (a, b) { return a[0] - b[0]; });
      var prios = order.slice(0, 3).map(function (x) { return DIMS[x[1]]; });

      result.querySelector('[data-r="score"]').textContent = total + '%';
      result.querySelector('[data-r="level"]').textContent = level[0];
      result.querySelector('[data-r="levelText"]').textContent = level[1];
      var bars = result.querySelector('[data-r="bars"]');
      bars.innerHTML = '';
      DIMS.forEach(function (d, i) {
        var pct = Math.round(scores[i] / 3 * 100);
        var row = document.createElement('div');
        row.className = 'bar' + (scores[i] <= 1 ? ' low' : '');
        row.innerHTML = '<span></span><div class="track"><div class="fill"></div></div><span class="v"></span>';
        row.children[0].textContent = d.n;
        row.querySelector('.fill').style.width = Math.max(pct, 3) + '%';
        row.children[2].textContent = pct + '%';
        bars.appendChild(row);
      });
      var ul = result.querySelector('[data-r="prios"]');
      ul.innerHTML = '';
      prios.forEach(function (d) {
        var li = document.createElement('li');
        var b = document.createElement('strong');
        b.textContent = d.n + '. ';
        li.appendChild(b);
        li.appendChild(document.createTextNode(d.r));
        ul.appendChild(li);
      });
      last = { puntuacion: total + '%', nivel: level[0], prioridades: prios.map(function (d) { return d.n; }).join(', '),
        detalle: DIMS.map(function (d, i) { return d.n + ' ' + scores[i] + '/3'; }).join('; ') };
      result.hidden = false;
      result.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });

    if (sendForm) {
      sendForm._extra = function () { return last ? Object.assign({ tipo: 'diagnostico-360' }, last) : {}; };
    }
  }
})();
