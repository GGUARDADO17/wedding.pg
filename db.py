import os, sqlite3
from datetime import date, datetime

# Railway provides DATABASE_URL for PostgreSQL, fallback to SQLite locally
DATABASE_URL = os.environ.get("DATABASE_URL", "")
USE_PG = DATABASE_URL.startswith("postgresql") or DATABASE_URL.startswith("postgres")

if USE_PG:
    import psycopg2
    import psycopg2.extras

CATEGORIAS = {
    "Ceremonia":    ["Iglesia / Venue","Decoración altar","Música en vivo","Flores","Iluminación"],
    "Recepción":    ["Salón","Catering","Torta","Barra de bebidas","Mesa de dulces"],
    "Fotografía":   ["Fotógrafo","Video / Drone","Álbum","Photo booth"],
    "Vestuario":    ["Vestido de novia","Traje novio","Damas de honor","Anillos y accesorios"],
    "Flores":       ["Bouquet novia","Arreglos mesa","Decoración general","Corsages"],
    "Música":       ["DJ","Banda en vivo","Sound system","Playlist"],
    "Invitados":    ["Invitaciones","Seating cards","Regalos / Souvenirs","Transporte invitados"],
    "Luna de miel": ["Vuelos","Hotel","Tours","Seguro viaje"],
    "Otros":        ["Coordinadora","Maquillaje y peinado","Papelería","Imprevistos"],
}

# ── CONNECTION ────────────────────────────────────────────────────────────────
def get_conn():
    if USE_PG:
        url = DATABASE_URL
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        conn = psycopg2.connect(url, cursor_factory=psycopg2.extras.RealDictCursor)
        return conn
    else:
        db_path = os.path.join(os.path.dirname(__file__), "boda.db")
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        return conn

def ph():
    """Placeholder: %s for PG, ? for SQLite"""
    return "%s" if USE_PG else "?"

def execute(conn, sql, params=()):
    """Execute and return cursor"""
    # Replace ? with %s if using PG
    if USE_PG:
        sql = sql.replace("?", "%s")
    c = conn.cursor()
    c.execute(sql, params)
    return c

def fetchall(conn, sql, params=()):
    c = execute(conn, sql, params)
    rows = c.fetchall()
    return [dict(r) for r in rows]

def fetchone(conn, sql, params=()):
    c = execute(conn, sql, params)
    row = c.fetchone()
    return dict(row) if row else None

# ── INIT DB ────────────────────────────────────────────────────────────────────
def init_db():
    conn = get_conn()
    c = conn.cursor()

    if USE_PG:
        c.execute('''CREATE TABLE IF NOT EXISTS presupuesto (
            id TEXT PRIMARY KEY, titulo TEXT, categoria TEXT, subcategoria TEXT, descripcion TEXT,
            proveedor TEXT, contacto TEXT, telefono TEXT, correo TEXT, encargado TEXT,
            presupuestado FLOAT DEFAULT 0, negociado FLOAT DEFAULT 0, real FLOAT DEFAULT 0,
            abonado FLOAT DEFAULT 0, saldo FLOAT DEFAULT 0, pct_avance FLOAT DEFAULT 0,
            estado TEXT DEFAULT 'Pendiente', metodo TEXT, comprobante TEXT, prioridad TEXT,
            fecha_creacion TEXT, fecha_vencimiento TEXT, notas TEXT,
            ab1 FLOAT, fec_ab1 TEXT, ab2 FLOAT, fec_ab2 TEXT, ab3 FLOAT, fec_ab3 TEXT,
            ab4 FLOAT, fec_ab4 TEXT, ab5 FLOAT, fec_ab5 TEXT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS abonos (
            id SERIAL PRIMARY KEY, gasto_id TEXT, num_abono INT, fecha TEXT,
            monto FLOAT, metodo TEXT, comprobante TEXT, responsable TEXT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS proveedores (
            id TEXT PRIMARY KEY, nombre TEXT, telefono TEXT, correo TEXT,
            encargado TEXT, direccion TEXT, categoria TEXT, notas TEXT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS config (
            clave TEXT PRIMARY KEY, valor TEXT
        )''')
    else:
        c.execute('''CREATE TABLE IF NOT EXISTS presupuesto (
            id TEXT PRIMARY KEY, titulo TEXT, categoria TEXT, subcategoria TEXT, descripcion TEXT,
            proveedor TEXT, contacto TEXT, telefono TEXT, correo TEXT, encargado TEXT,
            presupuestado REAL DEFAULT 0, negociado REAL DEFAULT 0, real REAL DEFAULT 0,
            abonado REAL DEFAULT 0, saldo REAL DEFAULT 0, pct_avance REAL DEFAULT 0,
            estado TEXT DEFAULT "Pendiente", metodo TEXT, comprobante TEXT, prioridad TEXT,
            fecha_creacion TEXT, fecha_vencimiento TEXT, notas TEXT,
            ab1 REAL, fec_ab1 TEXT, ab2 REAL, fec_ab2 TEXT, ab3 REAL, fec_ab3 TEXT,
            ab4 REAL, fec_ab4 TEXT, ab5 REAL, fec_ab5 TEXT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS abonos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, gasto_id TEXT, num_abono INT, fecha TEXT,
            monto REAL, metodo TEXT, comprobante TEXT, responsable TEXT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS proveedores (
            id TEXT PRIMARY KEY, nombre TEXT, telefono TEXT, correo TEXT,
            encargado TEXT, direccion TEXT, categoria TEXT, notas TEXT
        )''')
        c.execute('''CREATE TABLE IF NOT EXISTS config (clave TEXT PRIMARY KEY, valor TEXT)''')

    # Default config
    for k, v in [("titulo_presupuesto","Presupuesto Boda 2025"),
                 ("nombres_novios",""),("fecha_boda",""),
                 ("total_invitados",""),("presupuesto_total","")]:
        if USE_PG:
            c.execute("INSERT INTO config(clave,valor) VALUES(%s,%s) ON CONFLICT(clave) DO NOTHING", (k,v))
        else:
            c.execute("INSERT OR IGNORE INTO config(clave,valor) VALUES(?,?)", (k,v))

    # Sample data — only insert if BOTH presupuesto AND proveedores are empty
    # This prevents re-inserting samples when user deletes all gastos
    if USE_PG:
        c.execute("SELECT COUNT(*) as n FROM presupuesto")
        n = c.fetchone()
        pres_count = n["n"] if isinstance(n, dict) else n[0]
        c.execute("SELECT COUNT(*) as n FROM proveedores")
        n2 = c.fetchone()
        prov_count = n2["n"] if isinstance(n2, dict) else n2[0]
    else:
        c.execute("SELECT COUNT(*) as n FROM presupuesto")
        pres_count = c.fetchone()[0]
        c.execute("SELECT COUNT(*) as n FROM proveedores")
        prov_count = c.fetchone()[0]

    if pres_count == 0 and prov_count == 0:
        _insert_sample(c)

    conn.commit()
    conn.close()

def _insert_sample(c):
    ins = '''INSERT INTO presupuesto
        (id,titulo,categoria,subcategoria,descripcion,proveedor,contacto,telefono,correo,encargado,
         presupuestado,negociado,real,abonado,saldo,pct_avance,estado,metodo,comprobante,prioridad,
         fecha_creacion,fecha_vencimiento,notas,ab1,fec_ab1,ab2,fec_ab2,ab3,fec_ab3,ab4,fec_ab4,ab5,fec_ab5)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)'''
    if USE_PG:
        ins = ins.replace("?","%s")

    sample_p = [
        ("B-001","Presupuesto Boda 2025","Ceremonia","Iglesia / Venue","Basílica Nuestra Señora","Parroquia Central","Padre Marcos","555-0001","parroquia@mail.com","Lic. Flores",3500,3200,3200,1600,1600,0.5,"Pago parcial","Transferencia","TRF-001","Alta","2025-01-10","2025-06-15","Confirmar fecha",1600,"2025-02-01",None,None,None,None,None,None,None,None),
        ("B-002","Presupuesto Boda 2025","Recepción","Salón","Jardín Villa Rosa","Eventos Villa Rosa","Sra. Carmen","555-0002","villa@mail.com","Ana G.",12000,11500,11500,5000,6500,0.43,"Pago parcial","Transferencia","TRF-002","Alta","2025-01-12","2025-06-15","Anticipo 5k",5000,"2025-03-01",None,None,None,None,None,None,None,None),
        ("B-003","Presupuesto Boda 2025","Fotografía","Fotógrafo","Paquete fotos + video","Studio Momentos","Luis Arenas","555-0003","luisa@foto.com","Luis A.",4500,4200,4200,2100,2100,0.5,"Pago parcial","Cheque","CHE-003","Alta","2025-01-15","2025-06-14","Sesión previa",2100,"2025-02-15",None,None,None,None,None,None,None,None),
        ("B-004","Presupuesto Boda 2025","Vestuario","Vestido de novia","Vestido encaje marfil","Atelier Blanc","Sofía Leal","555-0004","sofia@atelier.com","Sofía L.",3800,3500,3500,3500,0,1.0,"Pagado","Tarjeta","FAC-004","Alta","2025-01-20","2025-05-30","Pagado completo",3500,"2025-02-20",None,None,None,None,None,None,None,None),
        ("B-005","Presupuesto Boda 2025","Flores","Bouquet novia","Bouquet rosas blancas","Jardín Floral","Rosa Méndez","555-0005","rosa@floral.com","Rosa M.",1200,1100,1100,0,1100,0.0,"Pendiente","—","—","Media","2025-02-01","2025-06-10","Pendiente depósito",None,None,None,None,None,None,None,None,None,None),
        ("B-006","Presupuesto Boda 2025","Música","DJ","DJ + equipo sonido 6h","Sound Party","Marcos DJ","555-0006","marcos@dj.com","Marcos V.",2200,2000,2000,1000,1000,0.5,"Pago parcial","Efectivo","EFE-006","Media","2025-02-05","2025-06-15","Lista música entregada",1000,"2025-03-05",None,None,None,None,None,None,None,None),
        ("B-007","Presupuesto Boda 2025","Recepción","Catering","Cena 150 personas","Gourmet Events","Chef Ricardo","555-0007","chef@gourmet.com","Ricardo B.",9000,8500,8500,2500,6000,0.29,"Pago parcial","Transferencia","TRF-007","Alta","2025-02-08","2025-06-12","Menú degustación pendiente",2500,"2025-03-08",None,None,None,None,None,None,None,None),
        ("B-008","Presupuesto Boda 2025","Recepción","Torta","Torta 5 pisos fondant","Dulce Amor","Patricia Vega","555-0008","pv@dulce.com","Patricia V.",850,820,820,820,0,1.0,"Pagado","Transferencia","TRF-008","Media","2025-02-10","2025-06-13","Diseño aprobado",820,"2025-02-28",None,None,None,None,None,None,None,None),
        ("B-009","Presupuesto Boda 2025","Invitados","Invitaciones","Invitaciones premium 150","Papelería Elegante","Diana Cruz","555-0009","diana@papel.com","Diana C.",600,580,580,580,0,1.0,"Pagado","Efectivo","EFE-009","Baja","2025-02-12","2025-04-30","Entregadas",580,"2025-03-01",None,None,None,None,None,None,None,None),
        ("B-010","Presupuesto Boda 2025","Otros","Maquillaje y peinado","Novia + 3 damas","Beauty Studio","Camila Ríos","555-0010","camila@beauty.com","Camila R.",1400,1300,1300,650,650,0.5,"Pago parcial","Transferencia","TRF-010","Alta","2025-02-15","2025-06-14","Prueba el 1 de junio",650,"2025-03-15",None,None,None,None,None,None,None,None),
    ]
    for row in sample_p:
        c.execute(ins, row)

    ins_p = "INSERT INTO proveedores VALUES(?,?,?,?,?,?,?,?)"
    if USE_PG: ins_p = ins_p.replace("?","%s")
    for p in [
        ("PROV-001","Parroquia Central","555-0001","parroquia@mail.com","Padre Marcos","Centro","Ceremonia",""),
        ("PROV-002","Eventos Villa Rosa","555-0002","villa@mail.com","Sra. Carmen","Zona 10","Recepción",""),
        ("PROV-003","Studio Momentos","555-0003","luisa@foto.com","Luis Arenas","Zona 9","Fotografía",""),
        ("PROV-004","Atelier Blanc","555-0004","sofia@atelier.com","Sofía Leal","Zona 14","Vestuario",""),
        ("PROV-005","Jardín Floral","555-0005","rosa@floral.com","Rosa Méndez","Zona 1","Flores",""),
        ("PROV-006","Sound Party","555-0006","marcos@dj.com","Marcos DJ","Zona 4","Música",""),
        ("PROV-007","Gourmet Events","555-0007","chef@gourmet.com","Chef Ricardo","Zona 10","Recepción",""),
        ("PROV-008","Dulce Amor","555-0008","pv@dulce.com","Patricia Vega","Zona 13","Recepción",""),
        ("PROV-009","Papelería Elegante","555-0009","diana@papel.com","Diana Cruz","Zona 11","Invitados",""),
        ("PROV-010","Beauty Studio","555-0010","camila@beauty.com","Camila Ríos","Zona 15","Otros",""),
    ]:
        c.execute(ins_p, p)

    ins_a = "INSERT INTO abonos(gasto_id,num_abono,fecha,monto,metodo,comprobante,responsable) VALUES(?,?,?,?,?,?,?)"
    if USE_PG: ins_a = ins_a.replace("?","%s")
    for ab in [
        ("B-001",1,"2025-02-01",1600,"Transferencia","TRF-001","Sistema"),
        ("B-002",1,"2025-03-01",5000,"Transferencia","TRF-002","Sistema"),
        ("B-003",1,"2025-02-15",2100,"Cheque","CHE-003","Sistema"),
        ("B-004",1,"2025-02-20",3500,"Tarjeta","FAC-004","Sistema"),
        ("B-006",1,"2025-03-05",1000,"Efectivo","EFE-006","Sistema"),
        ("B-007",1,"2025-03-08",2500,"Transferencia","TRF-007","Sistema"),
        ("B-008",1,"2025-02-28",820,"Transferencia","TRF-008","Sistema"),
        ("B-009",1,"2025-03-01",580,"Efectivo","EFE-009","Sistema"),
        ("B-010",1,"2025-03-15",650,"Transferencia","TRF-010","Sistema"),
    ]:
        c.execute(ins_a, ab)

# ── DATA FUNCTIONS ────────────────────────────────────────────────────────────
def get_presupuesto():
    init_db()
    conn = get_conn()
    rows = fetchall(conn, "SELECT * FROM presupuesto ORDER BY id")
    conn.close()
    today = date.today()
    result = []
    for d in rows:
        venc = d.get("fecha_vencimiento","")
        try:
            vd = datetime.strptime(venc, "%Y-%m-%d").date() if venc else None
            d["dias_restantes"] = max(0,(vd-today).days) if vd else 0
            d["dias_vencidos"]  = max(0,(today-vd).days) if vd and today>vd else 0
        except:
            d["dias_restantes"] = 0
            d["dias_vencidos"]  = 0
        for k in ["presupuestado","negociado","real","abonado","saldo","pct_avance",
                  "ab1","ab2","ab3","ab4","ab5"]:
            d[k] = float(d.get(k) or 0)
        result.append(d)
    return result

def get_proveedores():
    init_db()
    conn = get_conn()
    rows = fetchall(conn, "SELECT * FROM proveedores ORDER BY nombre")
    conn.close()
    return rows

def _next_id(conn, table, prefix, substr_start):
    """Get next unique ID - works with SQLite Row, dict (psycopg2 RealDictRow), and tuple."""
    try:
        c = conn.cursor()
        c.execute(f"SELECT id FROM {table}")
        all_rows = c.fetchall()
        nums = []
        for row in all_rows:
            try:
                # Handle sqlite3.Row, dict (psycopg2 RealDictRow), and plain tuple
                if hasattr(row, 'keys'):          # sqlite3.Row or RealDictRow
                    id_val = row['id']
                elif isinstance(row, dict):        # plain dict
                    id_val = row.get('id','')
                else:                              # tuple/list
                    id_val = row[0]
                if str(id_val).startswith(prefix):
                    nums.append(int(str(id_val)[substr_start:]))
            except:
                pass
        return (max(nums) if nums else 0) + 1
    except Exception as e:
        import time
        return int(time.time() * 1000) % 90000 + 10000

def add_proveedor(data):
    init_db()
    conn = get_conn()
    n = _next_id(conn, "proveedores", "PROV-", 5)
    new_id = f"PROV-{n:03d}"
    q = "INSERT INTO proveedores VALUES(?,?,?,?,?,?,?,?)"
    if USE_PG: q = q.replace("?","%s")
    execute(conn, q, (new_id, data.get("nombre",""), data.get("telefono",""),
        data.get("correo",""), data.get("encargado",""), data.get("direccion",""),
        data.get("categoria",""), data.get("notas","")))
    conn.commit(); conn.close()
    return new_id

def update_proveedor(prov_id, data):
    init_db()
    conn = get_conn()
    execute(conn, '''UPDATE proveedores SET nombre=?,telefono=?,correo=?,encargado=?,
        direccion=?,categoria=?,notas=? WHERE id=?''',
        (data.get("nombre",""), data.get("telefono",""), data.get("correo",""),
         data.get("encargado",""), data.get("direccion",""), data.get("categoria",""),
         data.get("notas",""), prov_id))
    conn.commit(); conn.close()

def delete_proveedor(prov_id):
    init_db()
    conn = get_conn()
    execute(conn, "DELETE FROM proveedores WHERE id=?", (prov_id,))
    conn.commit(); conn.close()

def add_registro(data):
    init_db()
    conn = get_conn()
    n = _next_id(conn, "presupuesto", "B-", 2)
    new_id = f"B-{n:03d}"
    real = float(data.get("real", 0))
    q = '''INSERT INTO presupuesto
        (id,titulo,categoria,subcategoria,descripcion,proveedor,contacto,telefono,correo,encargado,
         presupuestado,negociado,real,abonado,saldo,pct_avance,estado,metodo,comprobante,prioridad,
         fecha_creacion,fecha_vencimiento,notas)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)'''
    if USE_PG: q = q.replace("?","%s")
    execute(conn, q, (new_id, data.get("titulo","Presupuesto Boda 2025"),
        data.get("categoria",""), data.get("subcategoria",""), data.get("descripcion",""),
        data.get("proveedor",""), data.get("contacto",""), data.get("telefono",""),
        data.get("correo",""), data.get("encargado",""),
        float(data.get("presupuestado",0)), float(data.get("negociado",0)), real,
        0, real, 0, "Pendiente", data.get("metodo",""), "",
        data.get("prioridad","Media"), date.today().isoformat(),
        data.get("fecha_vencimiento",""), data.get("notas","")))
    conn.commit(); conn.close()
    return new_id

def update_registro(gasto_id, data):
    init_db()
    conn = get_conn()
    row = fetchone(conn, "SELECT * FROM presupuesto WHERE id=?", (gasto_id,))
    if not row: conn.close(); return
    real = float(data.get("real", row["real"] or 0))
    abonado = float(row["abonado"] or 0)
    saldo = max(0, real - abonado)
    pct = round(abonado/real, 4) if real > 0 else 0
    execute(conn, '''UPDATE presupuesto SET titulo=?,categoria=?,subcategoria=?,descripcion=?,
        proveedor=?,contacto=?,telefono=?,correo=?,encargado=?,
        presupuestado=?,negociado=?,real=?,saldo=?,pct_avance=?,
        estado=?,metodo=?,prioridad=?,fecha_vencimiento=?,notas=? WHERE id=?''',
        (data.get("titulo", row["titulo"]), data.get("categoria", row["categoria"]),
         data.get("subcategoria", row["subcategoria"]), data.get("descripcion", row["descripcion"]),
         data.get("proveedor", row["proveedor"]), data.get("contacto", row["contacto"]),
         data.get("telefono", row["telefono"]), data.get("correo", row["correo"]),
         data.get("encargado", row["encargado"]),
         float(data.get("presupuestado", row["presupuestado"] or 0)),
         float(data.get("negociado", row["negociado"] or 0)),
         real, saldo, pct,
         data.get("estado", row["estado"]), data.get("metodo", row["metodo"]),
         data.get("prioridad", row["prioridad"]),
         data.get("fecha_vencimiento", row["fecha_vencimiento"]),
         data.get("notas", row["notas"]), gasto_id))
    conn.commit(); conn.close()

def delete_registro(gasto_id):
    init_db()
    conn = get_conn()
    execute(conn, "DELETE FROM presupuesto WHERE id=?", (gasto_id,))
    execute(conn, "DELETE FROM abonos WHERE gasto_id=?", (gasto_id,))
    conn.commit(); conn.close()

def add_abono(data):
    init_db()
    conn = get_conn()
    gasto_id = data.get("id")
    monto = float(data.get("monto", 0))
    fecha = data.get("fecha", date.today().isoformat())
    row = fetchone(conn, "SELECT * FROM presupuesto WHERE id=?", (gasto_id,))
    if not row: conn.close(); return
    abonado = float(row["abonado"] or 0) + monto
    real = float(row["real"] or 0)
    saldo = max(0, real - abonado)
    pct = round(abonado/real, 4) if real > 0 else 0
    estado = "Pagado" if pct>=1 else ("Pago parcial" if pct>0 else "Pendiente")
    num = fetchone(conn, "SELECT COUNT(*) as n FROM abonos WHERE gasto_id=?", (gasto_id,))["n"] + 1
    ab_slots = [("ab1","fec_ab1"),("ab2","fec_ab2"),("ab3","fec_ab3"),("ab4","fec_ab4"),("ab5","fec_ab5")]
    slot_col, fec_col = None, None
    for ac, fc in ab_slots:
        if not row.get(ac):
            slot_col, fec_col = ac, fc
            break
    if slot_col:
        execute(conn, f"UPDATE presupuesto SET abonado=?,saldo=?,pct_avance=?,estado=?,{slot_col}=?,{fec_col}=? WHERE id=?",
            (abonado, saldo, pct, estado, monto, fecha, gasto_id))
    else:
        execute(conn, "UPDATE presupuesto SET abonado=?,saldo=?,pct_avance=?,estado=? WHERE id=?",
            (abonado, saldo, pct, estado, gasto_id))
    q_ab = "INSERT INTO abonos(gasto_id,num_abono,fecha,monto,metodo,comprobante,responsable) VALUES(?,?,?,?,?,?,?)"
    if USE_PG: q_ab = q_ab.replace("?","%s")
    execute(conn, q_ab, (gasto_id, num, fecha, monto, data.get("metodo",""), data.get("comprobante",""), "Usuario"))
    conn.commit(); conn.close()

def get_config():
    init_db()
    conn = get_conn()
    rows = fetchall(conn, "SELECT clave, valor FROM config")
    conn.close()
    return {r["clave"]: r["valor"] for r in rows}

def update_config(data):
    init_db()
    conn = get_conn()
    for k, v in data.items():
        if USE_PG:
            execute(conn, "INSERT INTO config(clave,valor) VALUES(%s,%s) ON CONFLICT(clave) DO UPDATE SET valor=EXCLUDED.valor", (k,v))
        else:
            execute(conn, "INSERT OR REPLACE INTO config(clave,valor) VALUES(?,?)", (k,v))
    conn.commit(); conn.close()

def get_dashboard_data():
    rows = get_presupuesto()
    total_pres = sum(r["presupuestado"] for r in rows)
    total_real = sum(r["real"] for r in rows)
    total_ab   = sum(r["abonado"] for r in rows)
    total_pend = sum(r["saldo"] for r in rows)
    pct_ejec   = round(total_ab/total_real*100,1) if total_real>0 else 0
    vencidos   = [r for r in rows if r["dias_vencidos"]>0 and r["estado"]!="Pagado"]
    prox       = [r for r in rows if 0<r["dias_restantes"]<=30 and r["estado"]!="Pagado"]
    cats = {}
    for r in rows:
        c = r["categoria"]
        if c not in cats: cats[c] = {"presupuestado":0,"real":0,"abonado":0,"saldo":0}
        cats[c]["presupuestado"] += r["presupuestado"]
        cats[c]["real"]          += r["real"]
        cats[c]["abonado"]       += r["abonado"]
        cats[c]["saldo"]         += r["saldo"]
    provs = {}
    for r in rows:
        p = r.get("proveedor","")
        if p and p != "—":
            if p not in provs: provs[p] = 0
            provs[p] += r["real"]
    return {
        "total_presupuestado": total_pres, "total_real": total_real,
        "total_abonado": total_ab, "total_pendiente": total_pend,
        "pct_ejecutado": pct_ejec, "num_vencidos": len(vencidos),
        "num_prox_vencer": len(prox),
        "monto_vencido": sum(r["saldo"] for r in vencidos),
        "por_categoria": cats,
        "top_proveedores": sorted(provs.items(), key=lambda x: x[1], reverse=True)[:8],
        "registros": rows,
    }

def get_categorias():
    return CATEGORIAS
