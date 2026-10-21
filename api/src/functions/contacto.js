// POST /api/contacto — guarda los mensajes de los formularios de la web en Azure Table Storage.
// Configuración (Static Web App > Configuración > Variables de entorno):
//   CONTACTOS_CONNECTION  cadena de conexión de la cuenta de almacenamiento
//   CONTACTOS_TABLA       nombre de la tabla (opcional, por defecto "contactos")
const { app } = require('@azure/functions');
const { TableClient } = require('@azure/data-tables');
const { randomUUID } = require('crypto');

const PERFILES = ['empresa', 'ayuntamiento', 'institucion', 'otro'];
const CAMPOS = { nombre: 120, email: 200, organizacion: 200, mensaje: 3000, perfil: 20,
  tipo: 40, puntuacion: 10, nivel: 40, prioridades: 300, detalle: 600 };

app.http('contacto', {
  methods: ['POST'],
  authLevel: 'anonymous',
  handler: async (request, context) => {
    let body;
    try { body = await request.json(); } catch { return { status: 400, jsonBody: { error: 'JSON no válido' } }; }
    if (body.web) return { status: 200, jsonBody: { ok: true } }; // campo trampa: bot

    const d = {};
    for (const [k, max] of Object.entries(CAMPOS)) {
      if (typeof body[k] === 'string' && body[k].trim()) d[k] = body[k].trim().slice(0, max);
    }
    if (!d.nombre || !d.email || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(d.email)) {
      return { status: 400, jsonBody: { error: 'Faltan nombre o correo válido' } };
    }
    if (!d.mensaje && d.tipo !== 'diagnostico-360') {
      return { status: 400, jsonBody: { error: 'Falta el mensaje' } };
    }
    if (d.perfil && !PERFILES.includes(d.perfil)) d.perfil = 'otro';

    const conn = process.env.CONTACTOS_CONNECTION;
    if (!conn) { context.error('CONTACTOS_CONNECTION no configurada'); return { status: 503, jsonBody: { error: 'Servicio no configurado' } }; }

    const table = TableClient.fromConnectionString(conn, process.env.CONTACTOS_TABLA || 'contactos');
    try { await table.createTable(); } catch (e) { if (e.statusCode !== 409) throw e; }

    const now = new Date();
    await table.createEntity({
      partitionKey: now.toISOString().slice(0, 7),           // año-mes
      rowKey: `${now.toISOString()}_${randomUUID().slice(0, 8)}`,
      origen: request.headers.get('referer') || '',
      ...d,
    });
    context.log(`Contacto recibido: ${d.perfil || 'sin perfil'} ${d.tipo || 'contacto'}`);
    return { status: 200, jsonBody: { ok: true } };
  },
});
